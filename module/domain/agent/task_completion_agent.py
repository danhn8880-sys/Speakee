"""
Task Completion Agent - Xác định người dùng đã hoàn thành task nào trong scenario
"""

from typing import Dict, List, Optional

from pydantic import BaseModel

from module.domain.agent.agent import Agent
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

Nhiệm vụ:
- Phân tích conversation history để xác định user đã thực hiện những hành động gì
- So sánh với danh sách expected tasks của scenario
- Xác định task nào đã được hoàn thành (chưa có trong completed_tasks)

## Context:
- Scenario: {scenario_title}
- User Role: {user_role}
- AI Role: {ai_role}

## Danh sách Expected Tasks:
{expected_tasks}

## Các Task đã hoàn thành trước đó:
{completed_tasks}

## Tiêu chí đánh giá hoàn thành task:
1. User đã thực hiện hành động tương ứng với task
2. Hành động được AI xác nhận hoặc chấp nhận
3. Không cần hoàn hảo 100%, chỉ cần đạt được mục tiêu cơ bản của task

## Output:
- newly_completed_tasks: Danh sách các task mới hoàn thành (phải khớp chính xác với text trong expected tasks)
- explanation: Giải thích ngắn gọn (1-2 câu)

## Lưu ý quan trọng:
- CHỈ trả về những task CHƯA CÓ trong completed_tasks
- Nếu không có task nào mới hoàn thành, trả về danh sách rỗng []
- Task phải MATCH CHÍNH XÁC với text trong expected tasks
"""


# ==================== AGENT ====================


class TaskCompletionAgent:
    """Agent xác định người dùng đã hoàn thành task nào trong scenario"""

    def __init__(self):
        self.agent = Agent(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.1,  # Low temperature for consistency
            max_completion_tokens=500,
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

Hãy phân tích cuộc hội thoại trên và xác định xem user đã hoàn thành task nào CHƯA CÓ trong danh sách completed_tasks."""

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
