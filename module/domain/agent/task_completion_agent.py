"""
Task Completion Agent - Xác định người dùng đã hoàn thành task nào trong scenario
"""

from typing import Dict, List, Optional

from pydantic import BaseModel

from module.domain.agent.new_agent import Agent, KeyManager
from module.utils.log import Logger

# ==================== SCHEMAS ====================


class TaskCompletionResponse(BaseModel):
    """Response từ Task Completion Agent"""

    newly_completed_tasks: List[str] = []  # Danh sách các task vừa được hoàn thành
    explanation: Optional[str] = (
        None  # Giải thích vì sao task được đánh giá là hoàn thành
    )


# ==================== PROMPTS ====================

TASK_COMPLETION_SYSTEM_PROMPT = """Bạn là Task Completion Agent - chuyên phân tích cuộc hội thoại để xác định người dùng đã hoàn thành nhiệm vụ nào.

## NHIỆM VỤ:
Phân tích conversation history để:
1. Xác định hành động/kết quả mà user đã đạt được
2. So sánh với danh sách expected tasks
3. Trả về danh sách task MỚI được hoàn thành (chưa có trong completed_tasks)

## CONTEXT:
- Scenario: {scenario_title}
- User Role: {user_role}
- AI Role: {ai_role}

## DANH SÁCH EXPECTED TASKS:
{expected_tasks}

## DANH SÁCH TASKS ĐÃ HOÀN THÀNH (bỏ qua những task này):
{completed_tasks}

## TIÊU CHÍ ĐÁNH GIÁ HOÀN THÀNH:
1. User đã thực hiện hành động/nói lời tương ứng với task
2. AI hoặc context trong conversation confirm/accept hành động đó
3. Đạt được mục tiêu CƠ BẢN của task (không cần hoàn hảo)
4. Hành động xảy ra trong conversation (không phải giả định)

## VÍ DỤ:
Task: "Yêu cầu mở cửa"
 - Hoàn thành nếu user nói: "Mở cửa giúp tôi", "Bạn có thể mở cửa được không?"
 - KHÔNG hoàn thành nếu: user chỉ hỏi "Cửa đó là gì?"

Task: "Hoàn thành thanh toán"
 - Hoàn thành nếu user: "Tôi dùng thẻ tín dụng", AI respond "Thanh toán thành công"
 - KHÔNG hoàn thành nếu: user chỉ nói "Thanh toán thế nào?"

## OUTPUT FORMAT - JSON:
{{
  "newly_completed_tasks": ["Task 1", "Task 2"],
  "explanation": "Giải thích tại sao (1-2 câu)"
}}

## LƯU Ý QUAN TRỌNG:
- Phải MATCH VĀO TEXT của expected tasks (sao chép nguyên đúng từ danh sách)
- CHỈ trả về task CHƯA CÓ trong completed_tasks
- Nếu không có task nào mới hoàn thành → trả về empty list: []
- Hành động phải RÕ RÀNG xảy ra trong conversation, không phải dự đoán
- Nếu task không rõ ràng hoàn thành → KHÔNG trả về (an toàn hơn false positive)
"""


# ==================== AGENT ====================


class TaskCompletionAgent:
    """Agent xác định người dùng đã hoàn thành task nào trong scenario"""

    def __init__(self, key_manager: Optional[KeyManager] = None):
        self.agent = Agent(
            temperature=0.1,  # Low temperature for consistency
            max_completion_tokens=500,
            key_manager=key_manager,
        )

    async def check_completion(
        self,
        conversation_history: List[Dict[str, str]],
        expected_result: List[str],
        completed_tasks: List[str],
        scenario_title: str,
        user_role: str,
        ai_role: str,
    ) -> TaskCompletionResponse:
        """
        Kiểm tra xem user đã hoàn thành task nào trong expected_result

        Args:
            conversation_history: Lịch sử hội thoại [{role, content}]
            expected_result: Danh sách các task cần hoàn thành từ scenario
            completed_tasks: Danh sách các task đã hoàn thành (từ session)
            scenario_title: Tên scenario
            user_role: Vai trò của user
            ai_role: Vai trò của AI

        Returns:
            TaskCompletionResponse với danh sách newly_completed_tasks
        """
        try:
            # Skip nếu không có expected_result hoặc đã hoàn thành hết
            if not expected_result:
                Logger.debug("[TaskCompletionAgent] No expected_result, skipping")
                return TaskCompletionResponse(
                    newly_completed_tasks=[], explanation=None
                )

            remaining_tasks = [
                task for task in expected_result if task not in (completed_tasks or [])
            ]
            if not remaining_tasks:
                Logger.debug("[TaskCompletionAgent] All tasks already completed")
                return TaskCompletionResponse(
                    newly_completed_tasks=[],
                    explanation="Tất cả task đã được hoàn thành",
                )

            # Build conversation history string
            history_str = ""
            if conversation_history:
                for msg in conversation_history[-10:]:  # Chỉ lấy 10 messages gần nhất
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "")
                    history_str += f"- {role.upper()}: {content}\n"

            # Format expected tasks
            expected_tasks_str = "\n".join([f"- {task}" for task in expected_result])
            completed_tasks_str = (
                "\n".join([f"- {task}" for task in (completed_tasks or [])])
                if completed_tasks
                else "Chưa có task nào được hoàn thành"
            )

            system_prompt = TASK_COMPLETION_SYSTEM_PROMPT.format(
                scenario_title=scenario_title,
                user_role=user_role,
                ai_role=ai_role,
                expected_tasks=expected_tasks_str,
                completed_tasks=completed_tasks_str,
            )

            user_prompt = f"""Conversation History:
{history_str}

## NHIỆM VỤ:
Dựa vào cuộc hội thoại ở trên, hãy:
1. Xác định những task nào được hoàn thành (trong danh sách EXPECTED TASKS)
2. Chỉ trả về task MỚI hoàn thành (KHÔNG có trong DANH SÁCH TASKS ĐÃ HOÀN THÀNH)
3. Đảm bảo task hoàn thành RÕ RÀNG từ cuộc hội thoại, không phải đoán
4. Trả về kết quả theo FORMAT JSON được yêu cầu"""

            Logger.info(
                f"[TaskCompletionAgent] Checking {len(remaining_tasks)} remaining tasks"
            )

            result: TaskCompletionResponse = await self.agent.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_schema=TaskCompletionResponse,
            )

            # Validate: chỉ giữ lại những task có trong expected_result và chưa complete
            validated_tasks = [
                task
                for task in result.newly_completed_tasks
                if task in expected_result and task not in (completed_tasks or [])
            ]

            if validated_tasks:
                Logger.info(
                    f"[TaskCompletionAgent] Newly completed tasks: {validated_tasks}"
                )
            else:
                Logger.debug("[TaskCompletionAgent] No new tasks completed")

            return TaskCompletionResponse(
                newly_completed_tasks=validated_tasks,
                explanation=result.explanation,
            )

        except Exception as e:
            Logger.exception(f"[TaskCompletionAgent] Error: {e}", exc_info=True)
            return TaskCompletionResponse(newly_completed_tasks=[], explanation=None)


# ==================== STANDALONE TEST ====================

if __name__ == "__main__":
    import asyncio

    async def test():
        agent = TaskCompletionAgent()

        # Sample data
        conversation_history = [
            {
                "role": "ai",
                "content": "Hello! Welcome to the supermarket. How can I help you today?",
            },
            {"role": "user", "content": "Hi, I'd like to pay for these items please."},
            {
                "role": "ai",
                "content": "Sure! Let me scan these products for you. That will be $25.50 in total.",
            },
            {"role": "user", "content": "Can I pay by credit card?"},
            {
                "role": "ai",
                "content": "Of course! Please insert or tap your card on the terminal.",
            },
            {"role": "user", "content": "Done! Here you go."},
            {
                "role": "ai",
                "content": "Payment successful! Here's your receipt. Thank you for shopping with us!",
            },
        ]

        expected_result = [
            "Hoàn thành quét mã sản phẩm và tính tiền chính xác.",
            "Hỗ trợ khách hàng chọn phương thức thanh toán phù hợp và xử lý giao dịch thành công.",
        ]

        completed_tasks = []

        result = await agent.check_completion(
            conversation_history=conversation_history,
            expected_result=expected_result,
            completed_tasks=completed_tasks,
            scenario_title="Thanh Toán Tại Quầy Siêu Thị",
            user_role="Khách hàng",
            ai_role="Thu ngân siêu thị",
        )

        print(f"Newly completed tasks: {result.newly_completed_tasks}")
        print(f"Explanation: {result.explanation}")

    asyncio.run(test())
