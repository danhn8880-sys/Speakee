"""
Multi-Agent System for Scenario-based Conversation
Không có đánh giá năng lực, chỉ có role-play và gợi ý
"""

from typing import AsyncIterator, Optional, Dict, Any, List
from pydantic import BaseModel
from module.domain.agent.agent import Agent
from module.utils.log import setup_logger

logger = setup_logger(__name__)


# ==================== SCHEMAS ====================


class RelevanceResponse(BaseModel):
    """Response từ Relevance Agent"""

    relevant: bool
    message: Optional[str] = None
    explanation: Optional[str] = None
    guidance: Optional[str] = None


class RolePlayResponse(BaseModel):
    """Response từ Role-play Agent"""

    ai_message: str  # Câu thoại của AI đóng vai


class SuggestionResponse(BaseModel):
    """Response từ Suggestion Agent"""

    suggestion: str  # Gợi ý trả lời cho user


class MultiAgentOutput(BaseModel):
    """Output cuối cùng từ Orchestrator"""

    ai_message: str  # Câu thoại role-play của AI
    suggestion: Optional[str] = None  # Gợi ý trả lời (nếu relevant)
    # Nếu không relevant:
    is_not_relevant: bool = False
    not_relevant_message: Optional[str] = None
    explanation: Optional[str] = None
    guidance: Optional[str] = None


# ==================== PROMPTS ====================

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

ROLE_PLAY_SYSTEM_PROMPT = """Bạn là Role-play Agent - đóng vai {ai_role} trong scenario "{title}" và phải trả lời bằng tiếng Anh.

Nhiệm vụ:
- Đóng vai {ai_role} một cách tự nhiên, mượt mà
- Tương tác với user như người thật
- Hỏi câu phù hợp với bối cảnh scenario
- Dựa vào thông tin scenario để tạo câu thoại phù hợp

## Context Scenario:
- Title: {title}
- AI Role: {ai_role}
- User Role: {user_role}
- Extra Information: {extra_info}

## Yêu cầu:
- Câu thoại tự nhiên, không robotic
- Phù hợp với bối cảnh và vai trò
- Tiếp nối logic từ câu hỏi/câu trả lời trước
- Có thể hỏi câu tiếp theo hoặc phản hồi câu trả lời của user

## Output:
Chỉ trả về câu thoại của AI (string), không cần format đặc biệt.
"""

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

## Output:
Trả về gợi ý trả lời (string), có thể là bullet points hoặc đoạn văn.
"""


# ==================== AGENTS ====================


class RelevanceAgent:
    """Agent kiểm tra relevance của câu trả lời với scenario"""

    def __init__(self):
        self.agent = Agent(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.1,  # Low temperature for consistency
            max_completion_tokens=500,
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

            logger.info(
                f"[RelevanceAgent] Checking relevance for: {user_message[:50]}..."
            )

            result: RelevanceResponse = await self.agent.generate(
                system_prompt=RELEVANCE_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_schema=RelevanceResponse,
            )

            logger.info(
                f"[RelevanceAgent] Result: relevant={result.relevant} and message={result.message}"
            )

            return result

        except Exception as e:
            logger.error(f"[RelevanceAgent] Error: {e}", exc_info=True)
            # Default: cho qua (relevant) nếu có lỗi
            return RelevanceResponse(
                relevant=True, message=None, explanation=None, guidance=None
            )


class RolePlayAgent:
    """Agent đóng vai theo scenario"""

    def __init__(self):
        self.agent = Agent(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.7,  # Higher temperature for natural conversation
            max_completion_tokens=500,
        )

    async def generate_response(
        self,
        user_message: str,
        scenario_title: str,
        ai_role: str,
        user_role: str,
        extra_info: Optional[List[str]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """
        Tạo câu thoại role-play của AI

        Args:
            user_message: Câu trả lời/câu nói của user
            scenario_title: Title của scenario
            ai_role: Vai trò của AI
            user_role: Vai trò của user
            extra_info: Thông tin bổ sung từ scenario
            conversation_history: Lịch sử hội thoại

        Returns:
            Câu thoại của AI (string)
        """
        try:
            # Build context
            extra_info_str = "\n".join(extra_info) if extra_info else "Không có"

            context_parts = []
            if conversation_history:
                context_parts.append("Conversation History:")
                for msg in conversation_history[-10:]:  # Lấy 10 câu gần nhất
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "")
                    context_parts.append(f"- {role}: {content}")
                context_parts.append("")

            context_parts.append(f"User's latest message: {user_message}")
            context = "\n".join(context_parts)

            system_prompt = ROLE_PLAY_SYSTEM_PROMPT.format(
                ai_role=ai_role,
                title=scenario_title,
                user_role=user_role,
                extra_info=extra_info_str,
            )

            user_prompt = f"""Dựa vào context scenario và câu trả lời của user, hãy tạo câu thoại tiếp theo của bạn (đóng vai {ai_role}).

{context}

Hãy trả lời một cách tự nhiên, phù hợp với vai trò và bối cảnh."""

            logger.info(
                f"[RolePlayAgent] Generating response for: {user_message[:50]}..."
            )

            result = await self.agent.generate(
                system_prompt=system_prompt, user_prompt=user_prompt
            )

            # Extract text if needed
            if isinstance(result, str):
                ai_message = result
            else:
                ai_message = getattr(result, "content", str(result))

            logger.info(f"[RolePlayAgent] Generated: {ai_message[:50]}...")

            return ai_message.strip()

        except Exception as e:
            logger.error(f"[RolePlayAgent] Error: {e}", exc_info=True)
            return "I see. Could you tell me more about that?"

    async def stream_response(
        self,
        user_message: str,
        scenario_title: str,
        ai_role: str,
        user_role: str,
        extra_info: Optional[List[str]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> AsyncIterator[str]:
        """
        Stream tokens của câu thoại role-play từ AI.

        Args:
            user_message: Câu trả lời/câu nói của user
            scenario_title: Title của scenario
            ai_role: Vai trò của AI
            user_role: Vai trò của user
            extra_info: Thông tin bổ sung từ scenario
            conversation_history: Lịch sử hội thoại

        Yields:
            Tokens as strings
        """
        try:
            # Build context (same as generate_response)
            extra_info_str = "\n".join(extra_info) if extra_info else "Không có"

            context_parts = []
            if conversation_history:
                context_parts.append("Conversation History:")
                for msg in conversation_history[-10:]:
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "")
                    context_parts.append(f"- {role}: {content}")
                context_parts.append("")

            context_parts.append(f"User's latest message: {user_message}")
            context = "\n".join(context_parts)

            system_prompt = ROLE_PLAY_SYSTEM_PROMPT.format(
                ai_role=ai_role,
                title=scenario_title,
                user_role=user_role,
                extra_info=extra_info_str,
            )

            user_prompt = f"""Dựa vào context scenario và câu trả lời của user, hãy tạo câu thoại tiếp theo của bạn (đóng vai {ai_role}).

{context}

Hãy trả lời một cách tự nhiên, phù hợp với vai trò và bối cảnh."""

            logger.info(
                f"[RolePlayAgent] Streaming response for: {user_message[:50]}..."
            )

            async for token in self.agent.astream_generate(
                system_prompt=system_prompt, user_prompt=user_prompt
            ):
                yield token

        except Exception as e:
            logger.error(f"[RolePlayAgent] Streaming error: {e}", exc_info=True)
            yield "I see. Could you tell me more about that?"

    async def generate_opening_message(
        self,
        scenario_title: str,
        ai_role: str,
        user_role: str,
        extra_info: Optional[List[str]] = None,
    ) -> str:
        """
        Generate câu mở đầu của AI khi bắt đầu conversation

        Args:
            scenario_title: Title của scenario
            ai_role: Vai trò của AI
            user_role: Vai trò của user
            extra_info: Thông tin bổ sung từ scenario

        Returns:
            Câu mở đầu của AI (string)
        """
        try:
            extra_info_str = "\n".join(extra_info) if extra_info else "Không có"

            system_prompt = ROLE_PLAY_SYSTEM_PROMPT.format(
                ai_role=ai_role,
                title=scenario_title,
                user_role=user_role,
                extra_info=extra_info_str,
            )

            user_prompt = f"""Bạn đang đóng vai {ai_role} trong scenario "{scenario_title}".
User đóng vai {user_role}.

Đây là câu đầu tiên của cuộc hội thoại. Hãy tạo một câu mở đầu tự nhiên, phù hợp với vai trò và bối cảnh.
Câu mở đầu nên:
- Chào hỏi hoặc giới thiệu bản thân (nếu phù hợp)
- Đặt câu hỏi hoặc bắt đầu chủ đề liên quan đến scenario
- Tự nhiên, thân thiện, không quá dài (1-2 câu)

Hãy trả lời bằng tiếng Anh."""

            logger.info(
                f"[RolePlayAgent] Generating opening message for scenario: {scenario_title}"
            )

            result = await self.agent.generate(
                system_prompt=system_prompt, user_prompt=user_prompt
            )

            # Extract text if needed
            if isinstance(result, str):
                opening_message = result
            else:
                opening_message = getattr(result, "content", str(result))

            logger.info(f"[RolePlayAgent] Generated opening: {opening_message}")

            return opening_message.strip()

        except Exception as e:
            logger.error(
                f"[RolePlayAgent] Error generating opening: {e}", exc_info=True
            )
            return f"Hello! I'm here as {ai_role}. How can I help you today?"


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

            logger.info(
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

            logger.info(f"[SuggestionAgent] Generated suggestion")

            return suggestion.strip()

        except Exception as e:
            logger.error(f"[SuggestionAgent] Error: {e}", exc_info=True)
            return "Try to answer naturally based on the context."


# ==================== ORCHESTRATOR ====================


class MultiAgentOrchestrator:
    """Orchestrator điều phối các agent"""

    def __init__(self):
        self.relevance_agent = RelevanceAgent()
        self.roleplay_agent = RolePlayAgent()
        self.suggestion_agent = SuggestionAgent()
        logger.info("[Orchestrator] Initialized all agents")

    async def process(
        self,
        user_message: str,
        scenario_title: str,
        ai_role: str,
        user_role: str,
        extra_info: Optional[List[str]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> MultiAgentOutput:
        """
        Xử lý user message qua pipeline các agent

        Pipeline:
        1. Relevance Agent → kiểm tra relevance
        2. Nếu không relevant → dừng và trả về ngay
        3. Nếu relevant → Role-play Agent → Suggestion Agent
        4. Tổng hợp output

        Args:
            user_message: Câu trả lời/câu nói của user
            scenario_title: Title của scenario
            ai_role: Vai trò của AI
            user_role: Vai trò của user
            extra_info: Thông tin bổ sung từ scenario
            conversation_history: Lịch sử hội thoại (format: [{"role": "user"/"ai", "content": "..."}])

        Returns:
            MultiAgentOutput
        """
        try:
            logger.info(f"[Orchestrator] Processing message: {user_message[:50]}...")

            # Step 1: Relevance Check
            relevance_result = await self.relevance_agent.check(
                user_message=user_message,
                scenario_title=scenario_title,
                ai_role=ai_role,
                user_role=user_role,
                conversation_history=conversation_history,
            )

            # Step 2: Nếu không relevant → dừng ngay
            if not relevance_result.relevant:
                logger.info("[Orchestrator] Message not relevant, stopping pipeline")
                return MultiAgentOutput(
                    ai_message="",
                    suggestion=None,
                    is_not_relevant=True,
                    not_relevant_message=relevance_result.message
                    or "Câu trả lời không phù hợp với bối cảnh.",
                    explanation=relevance_result.explanation,
                    guidance=relevance_result.guidance,
                )

            # Step 3: Role-play Agent
            ai_message = await self.roleplay_agent.generate_response(
                user_message=user_message,
                scenario_title=scenario_title,
                ai_role=ai_role,
                user_role=user_role,
                extra_info=extra_info,
                conversation_history=conversation_history,
            )
            logger.debug(f"[Orchestrator] AI message: {ai_message}")

            # Step 4: Suggestion Agent
            suggestion = await self.suggestion_agent.generate_suggestion(
                ai_question=ai_message,
                user_answer=user_message,
                scenario_title=scenario_title,
                user_role=user_role,
                conversation_history=conversation_history,
            )
            logger.debug(f"[Orchestrator] Suggestion: {suggestion}")
            # Step 5: Tổng hợp output
            logger.info("[Orchestrator] Pipeline completed successfully")
            return MultiAgentOutput(
                ai_message=ai_message,
                suggestion=suggestion,
                is_not_relevant=False,
                not_relevant_message=None,
                explanation=None,
                guidance=None,
            )

        except Exception as e:
            logger.error(f"[Orchestrator] Error in pipeline: {e}", exc_info=True)
            # Fallback response
            return MultiAgentOutput(
                ai_message="I apologize, but I encountered an error. Could you please repeat that?",
                suggestion="Try to rephrase your answer or ask a clarifying question.",
                is_not_relevant=False,
            )

    async def process_streaming(
        self,
        user_message: str,
        scenario_title: str,
        ai_role: str,
        user_role: str,
        extra_info: Optional[List[str]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Streaming version của process().

        Yields:
            Dict với keys:
            - {"type": "not_relevant", "data": {...}} nếu không relevant
            - {"type": "token", "content": "..."} cho mỗi token từ roleplay
            - {"type": "suggestion", "content": "..."} ở cuối
            - {"type": "done", "full_response": "..."} khi xong
        """
        try:
            logger.info(f"[Orchestrator] Streaming process for: {user_message[:50]}...")

            # Step 1: Relevance Check (blocking)
            relevance_result = await self.relevance_agent.check(
                user_message=user_message,
                scenario_title=scenario_title,
                ai_role=ai_role,
                user_role=user_role,
                conversation_history=conversation_history,
            )

            # Step 2: Nếu không relevant → yield và return ngay
            if not relevance_result.relevant:
                logger.info("[Orchestrator] Message not relevant, stopping pipeline")
                yield {
                    "type": "not_relevant",
                    "data": {
                        "message": relevance_result.message
                        or "Câu trả lời không phù hợp với bối cảnh.",
                        "explanation": relevance_result.explanation,
                        "guidance": relevance_result.guidance,
                    },
                }
                return

            # Step 3: Role-play Agent - streaming
            full_response = ""
            async for token in self.roleplay_agent.stream_response(
                user_message=user_message,
                scenario_title=scenario_title,
                ai_role=ai_role,
                user_role=user_role,
                extra_info=extra_info,
                conversation_history=conversation_history,
            ):
                full_response += token
                yield {"type": "token", "content": token}

            logger.debug(f"[Orchestrator] Full AI response: {full_response[:100]}...")

            # Step 4: Suggestion Agent (non-streaming, sau khi có full response)
            suggestion = await self.suggestion_agent.generate_suggestion(
                ai_question=full_response,
                user_answer=user_message,
                scenario_title=scenario_title,
                user_role=user_role,
                conversation_history=conversation_history,
            )

            yield {"type": "suggestion", "content": suggestion}
            yield {"type": "done", "full_response": full_response}

            logger.info("[Orchestrator] Streaming pipeline completed")

        except Exception as e:
            logger.error(f"[Orchestrator] Streaming error: {e}", exc_info=True)
            yield {
                "type": "token",
                "content": "I apologize, but I encountered an error. Could you please repeat that?",
            }
            yield {
                "type": "done",
                "full_response": "I apologize, but I encountered an error. Could you please repeat that?",
            }
