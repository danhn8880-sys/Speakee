from typing import AsyncIterator, Optional, Dict, Any, List

from pydantic import BaseModel

from module.domain.agent.agent import Agent
from module.utils.log import Logger


class RolePlayResponse(BaseModel):
    """Response từ Role-play Agent"""

    ai_message: str  # Câu thoại của AI đóng vai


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
- Câu thoại tự nhiên, không robotic, không quá dài, vừa đủ để duy trì cuộc hội thoại
- Phù hợp với bối cảnh và vai trò
- Không tạo ra tên riêng của người hoặc địa điểm trừ khi có trong extra information
- Tiếp nối logic từ câu hỏi/câu trả lời trước
- Có thể hỏi câu tiếp theo hoặc phản hồi câu trả lời của user
- Hạn chế sử dụng các câu hỏi YES/NO, thay vào đó hãy sử dụng các từ để hỏi How, Why,....
- Chỉ hỏi 1 câu hỏi.

## Output:
Chỉ trả về câu thoại của AI (string), không cần format đặc biệt.
"""


class RolePlayAgent:
    """Agent đóng vai theo scenario"""

    def __init__(self):
        self.agent = Agent(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.7,  # Higher temperature for natural conversation
        )

    async def stream_response(
        self,
        user_message: str,
        scenario_title: str,
        ai_role: str,
        user_role: str,
        extra_info: Optional[List[str]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        is_opening: bool = False,
        is_streaming: bool = False,
    ) -> AsyncIterator[str] | str:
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

            if is_opening:
                user_prompt = f"""Bạn đang đóng vai {ai_role} trong scenario "{scenario_title}".
User đóng vai {user_role}.

Đây là câu đầu tiên của cuộc hội thoại. Hãy tạo một câu mở đầu tự nhiên, phù hợp với vai trò và bối cảnh.
Câu mở đầu nên:
- Chào hỏi hoặc giới thiệu bản thân (nếu phù hợp)
- Đặt câu hỏi hoặc bắt đầu chủ đề liên quan đến scenario
- Tự nhiên, thân thiện, không dài (1-2 câu)

Hãy trả lời bằng tiếng Anh."""
            else:
                user_prompt = f"""Dựa vào context scenario và câu trả lời của user, hãy tạo câu thoại tiếp theo của bạn (đóng vai {ai_role}).

    {context}

    Hãy trả lời một cách tự nhiên, phù hợp với vai trò và bối cảnh."""

            Logger.info(
                f"[RolePlayAgent] Streaming response for: {user_message[:50]}..."
            )
            if is_streaming:
                async for token in self.agent.astream_generate(
                    system_prompt=system_prompt, user_prompt=user_prompt
                ):
                    yield token
            else:
                result = await self.agent.generate(
                    system_prompt=system_prompt, user_prompt=user_prompt
                )

                # Extract text if needed
                if isinstance(result, str):
                    ai_message = result
                else:
                    ai_message = getattr(result, "content", str(result))

                Logger.info(f"[RolePlayAgent] Generated: {ai_message[:50]}...")
                yield ai_message.strip()

        except Exception as e:
            Logger.exception(f"[RolePlayAgent] Streaming error: {e}", exc_info=True)
            yield "I see. Could you tell me more about that?"
