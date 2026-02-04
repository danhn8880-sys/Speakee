"""
Multi-Agent System for Scenario-based Conversation
Không có đánh giá năng lực, chỉ có role-play và gợi ý
"""

from typing import AsyncIterator, Optional, Dict, Any, List
from pydantic import BaseModel
from module.utils.log import Logger
from module.domain.agent.new_agent import KeyManager
from settings import settings
from .role_play_agent import RolePlayAgent
from .suggestion_agent import SuggestionAgent
from .relevance_agent import RelevanceAgent
from .task_completion_agent import TaskCompletionAgent


class MultiAgentOutput(BaseModel):
    """Output cuối cùng từ Orchestrator"""

    ai_message: str  # Câu thoại role-play của AI
    suggestion: Optional[str] = None  # Gợi ý trả lời (nếu relevant)
    # Nếu không relevant:
    is_not_relevant: bool = False
    not_relevant_message: Optional[str] = None
    explanation: Optional[str] = None
    guidance: Optional[str] = None
    # Task completion:
    newly_completed_tasks: List[str] = []  # Các task mới hoàn thành
    task_completion_explanation: Optional[str] = None  # Giải thích


class MultiAgentOrchestrator:
    """Orchestrator điều phối các agent"""

    def __init__(self):
        # Tạo shared KeyManager duy nhất
        keys = settings.API_KEYS_LIST
        self.key_manager = KeyManager(keys)
        Logger.info(f"[Orchestrator] Initialized shared KeyManager with {len(keys)} keys")
        
        # Truyền KeyManager vào tất cả agents
        self.roleplay_agent = RolePlayAgent(key_manager=self.key_manager)
        self.suggestion_agent = SuggestionAgent(key_manager=self.key_manager)
        #self.relevance_agent = RelevanceAgent(key_manager=self.key_manager)
        self.task_completion_agent = TaskCompletionAgent(key_manager=self.key_manager)
        Logger.info("[Orchestrator] Initialized all agents with shared KeyManager")

    async def process_streaming(
        self,
        user_message: str,
        scenario_title: str,
        ai_role: str,
        user_role: str,
        extra_info: Optional[List[str]] = None,
        expected_result: Optional[List[str]] = None,
        completed_tasks: Optional[List[str]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        is_opening: bool = False,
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
            Logger.info(f"[Orchestrator] Streaming process for: {user_message[:50]}...")

            # # Step 1: Relevance Check (blocking)
            # relevance_result = await self.relevance_agent.check(
            #     user_message=user_message,
            #     scenario_title=scenario_title,
            #     ai_role=ai_role,
            #     user_role=user_role,
            #     conversation_history=conversation_history,
            # )

            # # Step 2: Nếu không relevant → yield và return ngay
            # if not relevance_result.relevant:
            #     Logger.info("[Orchestrator] Message not relevant, stopping pipeline")
            #     yield {
            #         "type": "not_relevant",
            #         "data": {
            #             "message": relevance_result.message
            #             or "Câu trả lời không phù hợp với bối cảnh.",
            #             "explanation": relevance_result.explanation,
            #             "guidance": relevance_result.guidance,
            #         },
            #     }
            #     return

            # Step 3: Role-play Agent - streaming
            full_response = ""
            async for token in self.roleplay_agent.stream_response(
                user_message=user_message,
                scenario_title=scenario_title,
                ai_role=ai_role,
                user_role=user_role,
                extra_info=extra_info,
                expected_result=expected_result,
                completed_tasks=completed_tasks,
                conversation_history=conversation_history,
                is_opening=is_opening,
                is_streaming=True,
            ):
                full_response += token
                yield {"type": "token", "content": token}

            Logger.debug(f"[Orchestrator] Full AI response: {full_response[:100]}...")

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

            Logger.info("[Orchestrator] Streaming pipeline completed")

        except Exception as e:
            Logger.exception(f"[Orchestrator] Streaming error: {e}")
            yield {
                "type": "token",
                "content": "I apologize, but I encountered an error. Could you please repeat that?",
            }
            yield {
                "type": "done",
                "full_response": "I apologize, but I encountered an error. Could you please repeat that?",
            }
