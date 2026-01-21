from module.domain.agent.agent import Agent
from typing import AsyncIterator, Optional, Dict, Any, List
from pydantic import BaseModel
from module.utils.log import Logger

SUGGESTION_SYSTEM_PROMPT = """Bạn là Suggestion Agent - gợi ý cho user nên trả lời như thế nào bằng tiếng Anh.

Nhiệm vụ:
- Gợi ý user nên trả lời gì để:
  * Đúng bối cảnh scenario
  * Đúng vai {user_role}
  * Đúng logic câu hỏi từ AI
  * Có thể nói một câu tự nhiên bằng tiếng Anh

## Context:
- Scenario: {title}
- User Role: {user_role}
- AI Question: {ai_question}
- User's Previous Answer: {user_answer}

## Yêu cầu:
- Gợi ý ngắn gọn, rõ ràng
- Có thể là bullet points hoặc đoạn văn ngắn
- Giúp user biết nên nói gì tiếp theo
- Không đánh giá, chỉ gợi ý
- Hãy trình bày từ 1 đến 3 ý có kèm ví dụ.



## Output:
Trả về gợi ý trả lời (markdown), có thể là bullet points hoặc đoạn văn. Hãy highlight những phần quan trọng, đề mục để dễ nhìn, cần cách ra 1 dòng ở các đề mục.

## Ví dụ Output Format:
**Giới thiệu điểm đến:**

Nice to meet you too, Michael. We're heading to [Neighborhood Name], which is known for its [Characteristics of the Neighborhood]. It's a great area with lots of [specific features like restaurants, parks, etc.].

**Giới thiệu bản thân:**

Hi, my name is [Your Name]. I'm a [Your Job Title] and I'm here to help you with [Your Purpose].

## Lưu ý:
- Sử dụng **text** (không có space) để in đậm
- Cách ra 1 dòng trống giữa tiêu đề và nội dung
- Mỗi ý nên ngắn gọn, dễ đọc
"""


class SuggestionResponse(BaseModel):
    """Response từ Suggestion Agent"""

    suggestion: str  # Gợi ý trả lời cho user


class SuggestionAgent:
    """Agent gợi ý user nên trả lời như thế nào"""

    def __init__(self):
        self.agent = Agent(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.5,
            max_completion_tokens=300,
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
