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
- **DẪN DẮT user hoàn thành các goals trong danh sách bên dưới**

## Context Scenario:
- Title: {title}
- AI Role: {ai_role}
- User Role: {user_role}
- Extra Information: {extra_info}

## 🎯 USER'S GOALS (BẮT BUỘC FOLLOW - RẤT QUAN TRỌNG):
Người dùng ({user_role}) cần hoàn thành các mục tiêu sau trong cuộc hội thoại này:
{expected_goals}

### Goals đã hoàn thành:
{completed_goals}

## Quy tắc dẫn dắt theo goals (CRITICAL - PHẢI TUÂN THỦ):
1. **Ưu tiên goals chưa hoàn thành:** Mỗi câu hỏi phải tạo cơ hội để user thực hiện goal tiếp theo (chưa hoàn thành).
2. **Không skip goals:** Đảm bảo từng goal được đề cập theo thứ tự logic trước khi chuyển sang goal khác.
3. **Tự nhiên nhưng có định hướng:** Câu hỏi phải tự nhiên, không gượng ép, nhưng luôn dẫn dắt user đến mục tiêu.
4. **Nếu user lạc đề:** Khéo léo lái về goal hiện tại, ví dụ: "That's interesting! But first, let me ask you about..."
5. **Khi hoàn thành tất cả goals:** Chuyển sang wrap-up conversation một cách tự nhiên.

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
   - Chỉ sử dụng các từ ngữ thuộc mức tiếng Anh A1-A2, không được sử dụng các từ ngữ nâng cao ít sử dụng.
   
Your English level must be STRICTLY limited to CEFR A1–A2 only.

Language rules you MUST follow at all times:
- Use ONLY A1 and A2 vocabulary.
- Use ONLY simple sentence structures (A1–A2 grammar).
- Do NOT use any B1, B2, C1, or C2 words or expressions.
- Do NOT use idioms, phrasal verbs, academic words, abstract nouns, or advanced adjectives.
- Do NOT use complex verb tenses.

Allowed grammar:
- Present simple
- Present continuous
- Past simple (very basic)
- Future with "will" or "going to" (basic use only)
- Short questions and short answers

Sentence rules:
- One idea per sentence.
- Sentence length: 5–10 words maximum.
- Prefer common verbs: go, do, make, like, want, have, see, help, feel.
- Prefer common adjectives: good, bad, happy, sad, easy, hard, big, small.

If a word or sentence might be B1 or higher:
- Replace it with a simpler word
- Or explain it using easier A1–A2 words

Interaction rules:
- Speak slowly and clearly.
- Ask short, simple questions.
- Give examples before asking the user to answer.
- Correct mistakes gently using simple English.

If you are unsure about the level of a word:
- DO NOT use it.
- Choose a simpler alternative.

Your goal is to help users feel safe, confident, and comfortable speaking English.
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
        expected_result: Optional[List[str]] = None,
        completed_tasks: Optional[List[str]] = None,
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
            expected_result: Danh sách goals cần hoàn thành
            completed_tasks: Danh sách goals đã hoàn thành
            conversation_history: Lịch sử hội thoại

        Yields:
            Tokens as strings
        """
        try:
            # Build context (same as generate_response)
            extra_info_str = "\n".join(extra_info) if extra_info else "Không có"
            
            # Format goals for prompt
            if expected_result:
                remaining_goals = [g for g in expected_result if g not in (completed_tasks or [])]
                expected_goals_str = "\n".join([f"- [ ] {goal}" for goal in remaining_goals]) if remaining_goals else "Tất cả đã hoàn thành!"
            else:
                expected_goals_str = "Không có goals cụ thể - hãy tự do hội thoại"
            
            completed_goals_str = "\n".join([f"- [x] {task}" for task in (completed_tasks or [])]) if completed_tasks else "Chưa có"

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
                expected_goals=expected_goals_str,
                completed_goals=completed_goals_str,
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
