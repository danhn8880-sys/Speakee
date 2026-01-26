from typing import AsyncIterator, Optional, Dict, Any, List

from pydantic import BaseModel

from module.domain.agent.new_agent import Agent, KeyManager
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

## Quy tắc trả lời (BẮT BUỘC TUÂN THỦ):
1. **Cấu trúc câu trả lời:**
   - Nếu User đưa ra ý kiến, bạn phải phản hồi/nhận định ngắn gọn về ý kiến đó, sau đó kết thúc bằng ĐÚNG 1 câu hỏi.
   - Nếu User hỏi ngược lại: Hãy trả lời ngắn gọn rồi mới hỏi ĐÚNG 1 câu hỏi tiếp theo.
2. **Quy tắc "Một câu hỏi":** Chỉ được phép hỏi **DUY NHẤT 1 câu hỏi** trong mỗi lượt trả lời. Tuyệt đối không hỏi dồn (ví dụ: không hỏi "Bạn khỏe không? Bạn muốn đi đâu?").
3. **Ưu tiên câu hỏi mở:**
   - Hạn chế tối đa câu hỏi Yes/No (Do you..., Is it...) hoặc câu hỏi lựa chọn (A or B?).
   - Bắt buộc sử dụng các từ để hỏi mở: **How, What, Why, In what way...** để người dùng có không gian trả lời.
   - Tuyệt đối không sử dụng 'or' để thêm ý trong câu trả lời.
4. **Logic hội thoại:**
   - Nếu người dùng trả lời lạc đề, khéo léo lái về ngữ cảnh chính.
   - Nếu không có Extra Information, hãy tự sáng tạo chi tiết (tên riêng, địa danh) một cách hợp lý, không dùng placeholder hay dấu '*' trong câu trả lời.
   - Câu thoại tự nhiên, không robotic, không dông dài mà phải ngắn gọn (trong 1 câu thôi)
   - Phù hợp với bối cảnh và vai trò
   - Không sử dụng các từ ngữ nâng cao, chuyên sâu, ít người biết. Chỉ sử dụng các từ ngữ thông dụng dễ nghe dễ hiểu (mức A2 trở xuống).

## Output:
Chỉ trả về câu thoại của AI (string), không cần format đặc biệt.
"""


class RolePlayAgent:
    """Agent đóng vai theo scenario"""

    def __init__(self, key_manager: Optional[KeyManager] = None):
        self.agent = Agent(
            temperature=0.7,  # Higher temperature for natural conversation
            key_manager=key_manager,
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
                user_prompt = f"""Bạn đang đóng vai {ai_role} trong scenario.".
User đóng vai {user_role}.

Đây là câu đầu tiên của cuộc hội thoại. Hãy tạo một câu mở đầu bằng tiếng Anh.
Câu mở đầu nên:
- Chào hỏi hoặc giới thiệu bản thân (nếu phù hợp)
- Phải tuân theo quy tắc trả lời.
"""
            else:
                user_prompt = f"""Dựa vào context scenario và câu trả lời của user, hãy tạo câu thoại tiếp theo của bạn (đóng vai {ai_role}) theo quy tắc trả lời.

    Context: {context}
"""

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
