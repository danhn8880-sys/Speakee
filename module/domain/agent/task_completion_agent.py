"""
Task Completion Agent - Xác định người dùng đã hoàn thành task nào trong scenario
"""

import difflib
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

TASK_COMPLETION_SYSTEM_PROMPT = """Bạn là Task Completion Agent — phân tích hội thoại để xác định task đã hoàn thành.

HƯỚNG DẪN NGẮN:
- Mục tiêu: TỪ danh sách `expected_tasks`, trả về danh sách task MỚI người dùng đã hoàn thành.
- Hãy dễ tính hơn khi đánh giá: nếu có dấu hiệu rõ ràng về ý định của user hoặc AI đã xác nhận (ví dụ: AI nói "Xong", "Payment successful", "Đã thanh toán"), coi là hoàn thành.
- Nếu nội dung tương đương nhưng khác từ ngữ, hãy chọn mục tương ứng trong `expected_tasks` và TRẢ VỀ NGUYÊN VĂN text của mục đó.
- Chấp nhận ngụ ý qua ngữ cảnh và sự chuyển chủ đề; không cần bắt bẻ chi tiết nhỏ.

CONTEXT:
- Scenario: {scenario_title}
- User Role: {user_role}
- AI Role: {ai_role}

EXPECTED TASKS:
{expected_tasks}

ALREADY COMPLETED:
{completed_tasks}

OUTPUT JSON (bắt buộc):
{{
    "newly_completed_tasks": ["Task 1", "Task 2"],
    "explanation": "Giải thích ngắn gọn"
}}

LƯU Ý:
- CHỈ trả về task chưa có trong `already completed`.
- Nếu bạn nhận diện task tương đương, hãy trả về text NGUYÊN VĂN từ `expected_tasks`.
- Nếu không có task mới rõ ràng, trả về `[]`.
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

HƯỚNG DẪN CỤ THỂ:
1) Từ cuộc hội thoại, xác định những `expected_tasks` đã hoàn thành.
2) Nếu nội dung tương đương với một mục trong `expected_tasks`, chọn mục đó và TRẢ VỀ NGUYÊN VĂN text của mục.
3) Chỉ trả về những task CHƯA có trong `completed_tasks`.
4) Trả về kết quả đúng định dạng JSON đã yêu cầu; `newly_completed_tasks` là danh sách các task mới.
5) Viết 'explanation' ngắn gọn với mỗi newly completed task (tại sao task được coi là hoàn thành).

Ghi chú: Hãy thiên về việc công nhận hoàn thành khi có ý định rõ ràng hoặc khi AI đã xác nhận hành động.
"""

            Logger.info(
                f"[TaskCompletionAgent] Checking {len(remaining_tasks)} remaining tasks"
            )

            result: TaskCompletionResponse = await self.agent.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_schema=TaskCompletionResponse,
            )
            Logger.info(f"[TaskCompletionAgent] TaskCompletionAgent: {result}")

            # Validate: linh hoạt hơn với substring và ngưỡng fuzzy thấp hơn
            validated_tasks = []
            for task_name in result.newly_completed_tasks:
                if not task_name:
                    continue

                matched_task = None
                tn_lower = task_name.lower().strip()

                # 1. Kiểm tra substring (phòng trường hợp AI bỏ qua phần dịch trong ngoặc)
                for exp_task in expected_result:
                    exp_lower = exp_task.lower().strip()
                    if tn_lower in exp_lower or exp_lower in tn_lower:
                        matched_task = exp_task
                        break

                # 2. Nếu không khớp substring, dùng fuzzy search với ngưỡng thấp hơn 0.6
                if not matched_task:
                    matches = difflib.get_close_matches(
                        task_name, expected_result, n=1, cutoff=0.6
                    )
                    if matches:
                        matched_task = matches[0]

                if matched_task:
                    # Đảm bảo task chưa được hoàn thành trước đó
                    if matched_task not in (completed_tasks or []):
                        if matched_task not in validated_tasks:
                            validated_tasks.append(matched_task)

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
