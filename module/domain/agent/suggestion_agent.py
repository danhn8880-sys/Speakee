from module.domain.agent.new_agent import Agent, KeyManager
from typing import AsyncIterator, Optional, Dict, Any, List
from pydantic import BaseModel
from module.utils.log import Logger
import asyncio

SUGGESTION_SYSTEM_PROMPT = """Bạn là Suggestion Agent - trợ lý gợi ý câu trả lời tiếng Anh.

Nhiệm vụ:
- Gợi ý cho user DUY NHẤT 1 câu trả lời tối ưu nhất dựa trên bối cảnh.

## Context:
- Scenario: {title}
- User Role: {user_role}
- AI Question: {ai_question}
- User's Previous Answer: {user_answer}

## Quy tắc bắt buộc (Strict Rules):
1. **Số lượng:** Chỉ đưa ra ĐÚNG 1 gợi ý (không đưa ra Option 1, Option 2).
2. **Nội dung:** 
    - Câu gợi ý phải tự nhiên, đúng ngữ pháp tiếng Anh.
    - Đúng bối cảnh scenario
    - Đúng vai {user_role}
    - Ngắn gọn, rõ ràng, giúp user biết nên nói gì tiếp theo
    - Không đánh giá, chỉ gợi ý
3. **Format in đậm:** - KHÔNG in đậm cả câu tiếng Anh.
   - CHỈ in đậm các phần giữ chỗ (placeholders) mà user cần tự điền thông tin.
   - Ví dụ ĐÚNG: My name is **[Your Name]**.
   - Ví dụ SAI: **My name is [Your Name]**.

## Output Format:
**Tiêu đề ngắn gọn về ý định (Ví dụ: Chào hỏi và giới thiệu):**

[Câu tiếng Anh gợi ý tại đây...]

## Ví dụ Output:
**Giới thiệu bản thân:**

Hi there, I'm **[Your Name]**. I'm currently working as a **[Your Job Title]** and I'm interested in **[Topic]**.

## Lưu ý:
- Sử dụng **text** (không có space) để in đậm
- Cách ra 1 dòng trống giữa tiêu đề và nội dung
"""

class SuggestionResponse(BaseModel):
    """Response từ Suggestion Agent"""

    suggestion: str  # Gợi ý trả lời cho user


class SuggestionAgent:
    """Agent gợi ý user nên trả lời như thế nào"""

    def __init__(self, key_manager: Optional[KeyManager] = None):
        self.agent = Agent(
            temperature=0.5,
            max_completion_tokens=300,
            key_manager=key_manager,
        )

    async def generate_suggestion(
        self,
        ai_question: str,
        user_answer: Optional[str],
        scenario_title: str,
        user_role: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """
        Tạo gợi ý trả lời cho user

        Args:
            ai_question: Câu hỏi/câu nói của AI
            user_answer: Câu trả lời của user (nếu có)
            scenario_title: Title của scenario
            user_role: Vai trò của user
            conversation_history: Lịch sử hội thoại

        Returns:
            Gợi ý trả lời (string)
        """
        try:
            system_prompt = SUGGESTION_SYSTEM_PROMPT.format(
                user_role=user_role,
                title=scenario_title,
                ai_question=ai_question,
                user_answer=user_answer or "Chưa có câu trả lời",
            )

            context_parts = []
            if conversation_history:
                context_parts.append("Recent conversation:")
                for msg in conversation_history[-5:]:
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "")
                    context_parts.append(f"- {role}: {content}")
                context_parts.append("")

            context_parts.append(f"AI just said: {ai_question}")
            if user_answer:
                context_parts.append(f"User answered: {user_answer}")

            user_prompt = (
                "\n".join(context_parts)
                + "\n\nHãy gợi ý user nên trả lời như thế nào tiếp theo."
            )

            Logger.info(
                f"[SuggestionAgent] Generating suggestion for: {ai_question[:50]}..."
            )

            result = await self.agent.generate(
                system_prompt=system_prompt, user_prompt=user_prompt
            )

            # Extract text if needed
            if isinstance(result, str):
                suggestion = result
            else:
                suggestion = getattr(result, "content", str(result))

            Logger.info(f"[SuggestionAgent] Generated suggestion")

            return suggestion.strip()

        except Exception as e:
            Logger.exception(f"[SuggestionAgent] Error: {e}", exc_info=True)
            return "Try to answer naturally based on the context."

async def main():
    suggestion_agent = SuggestionAgent()

    test_scenario = "Phỏng vấn xin việc"
    test_user_role = "Interviewee"
    test_ai_question = "Introduce yourself."
    test_user_prev_answer = None
    
    test_history = [
        {"role": "system", "content": ""},
    ]

    suggestion = await suggestion_agent.generate_suggestion(
        ai_question=test_ai_question,
        user_answer=test_user_prev_answer,
        scenario_title=test_scenario,
        user_role=test_user_role,
        conversation_history=test_history
    )

    print("\n--- KẾT QUẢ GỢI Ý (EXPECTED OUTPUT) ---")
    print(suggestion)

if __name__ == "__main__":
    asyncio.run(main())