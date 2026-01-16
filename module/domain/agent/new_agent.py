import asyncio
import datetime
import json
from typing import Any, AsyncIterator, Dict, List, Optional, Union, Type

# LangChain & Google Imports
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai._common import GoogleGenerativeAIError
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel
from google.api_core.exceptions import ResourceExhausted, TooManyRequests
from langchain_core.output_parsers import JsonOutputParser

from settings import settings


from module.utils.log import Logger


class KeyManager:
    """Class quản lý việc xoay vòng API Key"""

    def __init__(self, keys: str):
        if not keys:
            Logger.error("GEMINI_API_KEYS not found in .env")
            raise ValueError("GEMINI_API_KEYS not found in .env")

        self.keys = keys
        self.current_index = 0
        self._lock = asyncio.Lock()
        Logger.info(f"Loaded {len(self.keys)} API keys.")

    async def rotate(self) -> str:
        """Chuyển sang key theo cơ chế Round-Robin"""
        async with self._lock:
            key = self.keys[self.current_index]
            # Tự động chuyển sang key tiếp theo cho lần gọi sau để phân tải đều (Load Balancing)
            self.current_index = (self.current_index + 1) % len(self.keys)
            return key


class Agent:
    def __init__(
        self,
        model: str = "models/gemma-3-27b-it",
        temperature: float = 0,
        max_completion_tokens: int = 7000,
        timeout: Optional[int] = 30,
    ) -> None:
        # Lấy keys từ env
        keys = settings.API_KEYS_LIST
        self.key_manager = KeyManager(keys)

        self.model_name = model
        self.temperature = temperature
        self.max_tokens = max_completion_tokens
        self.timeout = timeout
        # self.cache_model = None

    def _get_llm_instance(self, api_key: str):
        """Tạo một instance LLM mới với key cụ thể"""
        return ChatGoogleGenerativeAI(
            model=self.model_name,
            google_api_key=api_key,
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
            request_timeout=self.timeout,
            max_retries=0,
        )

    @staticmethod
    def _build_content(
        system_prompt: str,
        user_prompt: Union[str, List[Dict[str, Any]]],
        response_schema: Optional[Union[Type[BaseModel], Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        instruction = f"Instruction:\n{system_prompt if system_prompt else 'You are a helpful assistant.'}\n\n"

        # Nếu có schema, thêm hướng dẫn định dạng JSON vào prompt
        if response_schema:
            parser = JsonOutputParser(pydantic_object=response_schema)
            instruction += f"CRITICAL: Output MUST be a valid JSON object only.\n{parser.get_format_instructions()}\n\n"
        if isinstance(user_prompt, str):
            return [{"type": "text", "text": instruction + user_prompt}]
        user_prompt[0]["text"] = instruction + user_prompt[0]["text"]
        return user_prompt

    @staticmethod
    def _bind_response_schema(llm, response_schema):
        if response_schema is None:
            return llm
        if isinstance(response_schema, type) and issubclass(response_schema, BaseModel):
            return llm.with_structured_output(response_schema)
        if isinstance(response_schema, dict):
            return llm.bind(
                response_format={
                    "type": "json_schema",
                    "json_schema": response_schema,
                }
            )
        return llm

    async def _ainvoke_with_retry(
        self,
        messages: List[Any],
        tools: Optional[List[Any]] = None,
        response_schema: Optional[Union[Type[BaseModel], Dict[str, Any]]] = None,
        tool_choice: str = "auto",
    ) -> Any:
        """
        Hàm cốt lõi: Gọi LLM với cơ chế tự động đổi key khi gặp lỗi Quota.
        """
        while True:
            current_key = await self.key_manager.rotate()
            llm = self._get_llm_instance(current_key)
            Logger.info("Current key: ..." + current_key[-6:])

            # Bind tools nếu có
            if tools:
                llm = llm.bind_tools(tools)

            # if response_schema:
            #     final_llm = self._bind_response_schema(llm, response_schema)
            # else:
            #     final_llm = llm

            try:
                # Thực thi
                return await llm.ainvoke(messages)

            except (ResourceExhausted, TooManyRequests, GoogleGenerativeAIError) as e:
                # LangChain thường bọc lỗi gốc vào message của nó
                error_msg = str(e)
                if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                    Logger.error(
                        f"⚠️ Phát hiện hết Quota (429). Đang đổi Key... Chi tiết: {error_msg[:100]}"
                    )
                    await asyncio.sleep(0.5)
                    continue  # Quay lại vòng lặp while để thử key mới
                else:
                    # Nếu là lỗi GoogleGenerativeAIError khác không phải 429 thì ném tiếp
                    raise e

            except Exception as e:
                # Các lỗi khác (400, 500) thì throw luôn
                Logger.error(f"LLM Error: {e}")
                raise e

    async def generate(
        self,
        *,
        system_prompt: Optional[str] = None,
        user_prompt: Union[str, List[Dict[str, Any]]],
        response_schema: Optional[Union[Type[BaseModel], Dict[str, Any]]] = None,
        tools: Optional[List[Any]] = None,
        max_tool_rounds: int = 3,
    ) -> Any:
        messages: List[Any] = []

        messages.append(
            HumanMessage(
                content=self._build_content(system_prompt, user_prompt, response_schema)
            )
        )

        # --- Pha 1: Tool Execution Loop ---
        # Nếu có tools, chạy loop gọi tool trước
        if tools:
            history = messages[:]
            rounds = 0

            # Gọi LLM lần đầu để xem có tool call không
            ai_msg = await self._ainvoke_with_retry(history, tools=tools)
            history.append(ai_msg)

            name_to_tool = {
                getattr(t, "name", getattr(t, "name", None))
                or getattr(t, "__name__", ""): t
                for t in (tools or [])
            }

            while getattr(ai_msg, "tool_calls", None) and rounds < max_tool_rounds:
                tool_msgs: List[ToolMessage] = []
                for tc in ai_msg.tool_calls:
                    name = tc.get("name")
                    args = tc.get("args", {})
                    tool_id = tc.get("id")
                    tool_obj = name_to_tool.get(name)

                    if tool_obj is None:
                        tool_msgs.append(
                            ToolMessage(
                                content=f"Unknown tool: {name}",
                                name=name,
                                tool_call_id=tool_id,
                            )
                        )
                        continue

                    try:
                        Logger.info(f"Executing tool: {name}")
                        if hasattr(tool_obj, "ainvoke"):
                            result = await tool_obj.ainvoke(args)
                        elif hasattr(tool_obj, "invoke"):
                            result = tool_obj.invoke(args)
                        else:
                            result = tool_obj(**args)
                    except Exception as e:
                        result = f"Tool execution error: {e}"

                    tool_msgs.append(
                        ToolMessage(
                            content=str(result), name=name, tool_call_id=tool_id
                        )
                    )

                history.extend(tool_msgs)
                rounds += 1

                # Gọi lại LLM với lịch sử mới (bao gồm kết quả tool)
                ai_msg = await self._ainvoke_with_retry(history, tools=tools)
                history.append(ai_msg)

            # Cập nhật lại messages chính để chuẩn bị cho pha final response
            messages = history

        # --- Pha 2: Final Response (với Schema nếu có) ---
        # Gọi lần cuối (hoặc lần duy nhất nếu không có tools)
        final_response = await self._ainvoke_with_retry(
            messages, response_schema=response_schema
        )

        return (
            final_response
            if response_schema
            else getattr(final_response, "content", final_response)
        )

    async def astream_generate(
        self,
        *,
        system_prompt: Optional[str] = None,
        user_prompt: Union[str, List[Dict[str, Any]]],
    ) -> AsyncIterator[str]:
        """
        Stream tokens từ LLM.

        Note: Không hỗ trợ tools và response_schema trong streaming mode.

        Args:
            system_prompt: System prompt
            user_prompt: User prompt

        Yields:
            Tokens as strings
        """
        messages: List[Any] = []

        messages.append(
            HumanMessage(content=self._build_content(system_prompt, user_prompt))
        )

        # Logic retry cho stream hơi khác: nếu fail giữa chừng thì khó resume.
        # Ở đây ta retry khi bắt đầu stream (kết nối).
        while True:
            current_key = await self.key_manager.rotate()
            llm = self._get_llm_instance(current_key)
            current_attempt_content = ""
            try:
                async for chunk in llm.astream(messages):
                    content = getattr(chunk, "content", None)
                    if content:
                        current_attempt_content += content
                        yield content
                break  # Thành công thì thoát loop
            except (ResourceExhausted, TooManyRequests, GoogleGenerativeAIError) as e:
                # LangChain thường bọc lỗi gốc vào message của nó
                error_msg = str(e)
                if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                    Logger.error(
                        f"⚠️ Phát hiện hết Quota (429). Đang đổi Key... Chi tiết: {error_msg[:100]}"
                    )
                    # Thêm nội dung đã stream ra vào prompt nếu gặp lỗi -> tránh lặp
                    if current_attempt_content:
                        Logger.info(
                            f"🔄 Appending partial content to history: {len(current_attempt_content)} chars"
                        )
                        messages.append(AIMessage(content=current_attempt_content))
                    await asyncio.sleep(0.5)
                    continue  # Quay lại vòng lặp while để thử key mới
                else:
                    # Nếu là lỗi GoogleGenerativeAIError khác không phải 429 thì ném tiếp
                    raise e

            except Exception as e:
                # Các lỗi khác (400, 500) thì throw luôn
                Logger.error(f"LLM Error: {e}")
                raise e


class ResponseFormat(BaseModel):
    answer: str
    question: str


@tool
def now_iso():
    """Get the current time in ISO format"""
    return datetime.datetime.now().isoformat()


async def run_multiple_tasks(num_users: int):
    client = Agent()

    # Danh sách các câu hỏi giả lập từ 60 người dùng
    prompts = [
        f"Người dùng 1: Hãy viết một slogan ngắn gọn, chỉ trả về câu slogan thôi.",
        # f"Người dùng 2: Hãy cho biết hôm nay là ngày mấy.",
        # f"Người dùng 3: Hãy viết giúp tôi một câu cảm thán.",
        # f"Người dùng 3: Hãy cho biết một năm có mấy tháng.",
    ]

    Logger.info(f"🚀 Bắt đầu gửi {num_users} request đồng thời...")
    start_time = datetime.datetime.now()

    # Tạo danh sách các task (coroutines)
    tasks = [
        client.generate(
            system_prompt="Bạn là một trợ lý hữu ích.",
            user_prompt=p,
            response_schema=ResponseFormat,
        )
        for p in prompts
    ]

    # asyncio.gather sẽ chạy tất cả 60 task cùng lúc (parallel-like)
    # return_exceptions=True giúp chương trình không bị sập nếu 1 task lỗi
    results = await asyncio.gather(*tasks, return_exceptions=True)

    end_time = datetime.datetime.now()
    duration = (end_time - start_time).total_seconds()

    # Thống kê kết quả
    success_count = 0
    for i, res in enumerate(results):
        if isinstance(res, Exception):
            Logger.error(f"User {i+1} lỗi: {res}")
        else:
            success_count += 1
            # In thử kết quả của vài user đầu tiên
            if i < 3:
                print(f"--- Kết quả User {i+1} ---\n{res}...\n")

    Logger.info(f"✅ Hoàn thành {success_count}/{num_users} request.")
    Logger.info(f"⏱️ Tổng thời gian xử lý: {duration:.2f} giây.")


if __name__ == "__main__":
    asyncio.run(run_multiple_tasks(1))

# async def main():
#     client = Agent()

#     try:
#         res = await client.generate(
#             system_prompt="Bạn là trợ lý hữu ích.",
#             user_prompt="Bây giờ là mấy giờ?",
#             response_schema=ResponseFormat,
#             # tools=[now_iso]
#         )
#         print("Result:", res)
#     except Exception as e:
#         print(f"Final Error (Expected if keys are fake): {e}")

# if __name__ == "__main__":
#     asyncio.run(main())

# async def main():
#     client = Agent()

#     print("--- Bắt đầu nhận phản hồi (Streaming) ---")

#     try:
#         stream = client.astream_generate(
#             system_prompt="Bạn là một trợ lý ảo tiếng Việt thân thiện.",
#             user_prompt="Viết một bài thơ ngắn về trí tuệ nhân tạo."
#         )

#         async for chunk in stream:
#             print(chunk, end="", flush=True)

#         print("\n\n--- Kết thúc phản hồi ---")

#     except Exception as e:
#         print(f"\nLỗi trong quá trình stream: {e}")

# if __name__ == "__main__":
#     asyncio.run(main())
