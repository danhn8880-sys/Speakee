from typing import Dict, List, Optional

from pydantic import BaseModel

from module.domain.agent.new_agent import Agent, KeyManager
from module.utils.log import Logger

RELEVANCE_SYSTEM_PROMPT = """Bạn là Relevance Agent - chuyên kiểm tra nội dung hội thoại có liên quan đến scenario hay không và phải trả lời bằng tiếng Anh.

Nhiệm vụ:
- Kiểm tra câu trả lời của user có hợp với bối cảnh scenario không
- Đảm bảo hội thoại không lạc đề
- Nếu user trả lời lạc đề → trả về thông báo, giải thích và hướng dẫn

## Tiêu chí:
1. Relevant (Hợp lệ):
   - User trả lời đúng câu hỏi trong bối cảnh scenario
   - User hỏi lại để clarify (vẫn relevant)
   - User yêu cầu thêm context (vẫn relevant)
   - User nói "Cho tôi suy nghĩ một chút" (vẫn relevant)

2. NOT Relevant (Không hợp lệ):
   - Hoàn toàn off-topic, nói về chủ đề khác
   - Câu trả lời không liên quan gì đến scenario
   - Random text không có ý nghĩa
   - Câu trả lời chung chung, không address câu hỏi

## Output Format:
- relevant: boolean
- message: Thông báo nếu không relevant
- explanation: Giải thích vì sao không relevant
- guidance: Hướng dẫn user nên trả lời thế nào, tóm tắt lại scenario
"""


class RelevanceResponse(BaseModel):
    """Response từ Relevance Agent"""

    relevant: bool
    message: Optional[str] = None
    explanation: Optional[str] = None
    guidance: Optional[str] = None


class RelevanceAgent:
    """Agent kiểm tra relevance của câu trả lời với scenario"""

    def __init__(self, key_manager: Optional[KeyManager] = None):
        self.agent = Agent(
            temperature=0.1,  # Low temperature for consistency
            max_completion_tokens=500,
            key_manager=key_manager,
        )

    async def check(
        self,
        user_message: str,
        scenario_title: str,
        ai_role: str,
        user_role: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> RelevanceResponse:
        """
        Kiểm tra relevance của user message với scenario

        Args:
            user_message: Câu trả lời/câu nói của user
            scenario_title: Title của scenario
            ai_role: Vai trò của AI
            user_role: Vai trò của user
            conversation_history: Lịch sử hội thoại (optional)

        Returns:
            RelevanceResponse
        """
        try:
            # Build context
            context_parts = [
                f"Scenario: {scenario_title}",
                f"AI Role: {ai_role}",
                f"User Role: {user_role}",
            ]

            if conversation_history:
                context_parts.append("\nConversation History:")
                for msg in conversation_history[-5:]:  # Chỉ lấy 5 câu gần nhất
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "")
                    context_parts.append(f"- {role}: {content}")

            context = "\n".join(context_parts)

            user_prompt = f"""Context:
{context}

User's message:
{user_message}

Hãy kiểm tra xem câu trả lời của user có liên quan đến scenario không."""

            Logger.info(
                f"[RelevanceAgent] Checking relevance for: {user_message[:50]}..."
            )

            result: RelevanceResponse = await self.agent.generate(
                system_prompt=RELEVANCE_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_schema=RelevanceResponse,
            )

            Logger.info(
                f"[RelevanceAgent] Result: relevant={result.relevant} and message={result.message}"
            )

            return result

        except Exception as e:
            Logger.exception(f"[RelevanceAgent] Error: {e}", exc_info=True)
            # Default: cho qua (relevant) nếu có lỗi
            return RelevanceResponse(
                relevant=True, message=None, explanation=None, guidance=None
            )
