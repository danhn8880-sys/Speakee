import asyncio
import datetime
import random
from typing import Any, AsyncIterator, Dict, List, Optional, Union, Type

# LangChain & Google Imports
from google.genai.errors import ClientError, ServerError
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai._common import GoogleGenerativeAIError
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel
from google.api_core.exceptions import ResourceExhausted, TooManyRequests
from module.domain.agent.agent import Agent as BackupAgent, filter_thinking_text, filter_thinking_stream

from settings import settings


from module.utils.log import Logger


class KeyManager:
    """Class quản lý việc xoay vòng API Key"""

    def __init__(self, keys):
        if not keys:
            Logger.error("GEMINI_API_KEYS not found in .env")
            raise ValueError("GEMINI_API_KEYS not found in .env")

        self.keys = list(keys)
        random.shuffle(self.keys)

        self.current_index = 0
        self._lock = asyncio.Lock()
        Logger.info(f"Loaded {len(self.keys)} API keys.")

    async def rotate(self) -> str:
        """Chuyển sang key theo cơ chế Round-Robin"""
        async with self._lock:
            if not self.keys:
                raise ValueError("All Gemini API keys have been removed from KeyManager pool!")
            key = self.keys[self.current_index]
            # Tự động chuyển sang key tiếp theo cho lần gọi sau để phân tải đều (Load Balancing)
            self.current_index = (self.current_index + 1) % len(self.keys)
            return key

    async def remove_key(self, key: str):
        """Xóa key bị lỗi/hết hạn khỏi pool"""
        async with self._lock:
            if key in self.keys:
                self.keys.remove(key)
                if not self.keys:
                    self.current_index = 0
                else:
                    self.current_index = self.current_index % len(self.keys)
                Logger.warning(f"Removed invalid/expired key ...{key[-6:]} from pool. Remaining keys: {len(self.keys)}")


class Agent:
    def __init__(
        self,
        model: str = "gemini-2.5-flash",
        temperature: float = 0,
        max_completion_tokens: Optional[int] = None,
        timeout: Optional[int] = 10,
        key_manager: Optional["KeyManager"] = None,
    ) -> None:
        # Sử dụng KeyManager được truyền vào, hoặc tạo mới nếu không có
        if key_manager:
            self.key_manager = key_manager
        else:
            keys = settings.API_KEYS_LIST
            self.key_manager = KeyManager(keys)

        self.model_name = model
        self.temperature = temperature
        self.max_tokens = max_completion_tokens
        self.timeout = timeout
        self.backup_agent = BackupAgent(
            temperature=temperature,
            max_completion_tokens=max_completion_tokens,
            timeout=timeout
        )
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
    def _build_content(user_prompt):
        if isinstance(user_prompt, str):
            return [{"type": "text", "text": user_prompt}]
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
    
    async def _invoke_backup(
        self,
        messages: List[Any],
        tools: Optional[List[Any]] = None,
        response_schema: Optional[Union[Type[BaseModel], Dict[str, Any]]] = None,
        tool_choice: str = "auto",
    ) -> Any:
        """Hàm phụ trợ để gọi Backup LLM khi Gemini chết hết"""
        Logger.warning(f"🔄 Switching to Backup LLM ({settings.BK_LLM_MODEL})...")
        
        # Inject instruction to backup messages
        backup_messages = []
        has_system = False
        no_reasoning_inst = "\nIMPORTANT: Do not output any thinking process, reasoning steps, or thoughts. Do not use <think> tags. Answer directly."
        for msg in messages:
            if isinstance(msg, SystemMessage):
                new_content = msg.content + no_reasoning_inst
                backup_messages.append(SystemMessage(content=new_content))
                has_system = True
            else:
                backup_messages.append(msg)
        if not has_system:
            backup_messages.insert(0, SystemMessage(content=no_reasoning_inst.strip()))

        # Prefer the underlying LLM (e.g., ChatOpenAI) exposed by backup_agent
        backup_llm = getattr(self.backup_agent, "model", None)

        # If we have the raw LLM instance, operate on it (bind tools/schema)
        if backup_llm is not None:
            llm = backup_llm

            # Bind tools if supported
            if tools and hasattr(llm, "bind_tools"):
                try:
                    llm = llm.bind_tools(tools)
                except Exception:
                    pass

            # Bind schema using this module's helper (works for ChatOpenAI-like objects)
            if response_schema:
                try:
                    final_llm = self._bind_response_schema(llm, response_schema)
                except Exception:
                    final_llm = llm
            else:
                final_llm = llm

            # Try to pass tool_choice if supported
            if hasattr(final_llm, "bind"):
                try:
                    final_llm = final_llm.bind(tool_choice=tool_choice)
                except Exception:
                    pass

            # Call the LLM interface
            if hasattr(final_llm, "ainvoke"):
                resp = await final_llm.ainvoke(backup_messages)
                if not response_schema:
                    if hasattr(resp, "content") and isinstance(resp.content, str):
                        resp.content = filter_thinking_text(resp.content)
                    elif isinstance(resp, str):
                        resp = filter_thinking_text(resp)
                return resp
            elif hasattr(final_llm, "invoke"):
                # sync invoke on async path (run in thread) - best-effort
                loop = asyncio.get_running_loop()
                resp = await loop.run_in_executor(None, final_llm.invoke, backup_messages)
                if not response_schema:
                    if hasattr(resp, "content") and isinstance(resp.content, str):
                        resp.content = filter_thinking_text(resp.content)
                    elif isinstance(resp, str):
                        resp = filter_thinking_text(resp)
                return resp

        # As a fallback, try calling the BackupAgent's public `generate` (best-effort)
        try:
            resp = await self.backup_agent.generate(
                system_prompt=None,
                user_prompt=backup_messages,
                response_schema=response_schema,
                tools=tools,
                max_tool_rounds=0,
            )
            if not response_schema:
                if isinstance(resp, str):
                    resp = filter_thinking_text(resp)
                elif hasattr(resp, "content") and isinstance(resp.content, str):
                    resp.content = filter_thinking_text(resp.content)
            return resp
        except Exception as e:
            Logger.error(f"❌ Backup agent fallback failed: {e}")
            raise

    async def _ainvoke_with_retry(
        self,
        messages: List[Any],
        tools: Optional[List[Any]] = None,
        response_schema: Optional[Union[Type[BaseModel], Dict[str, Any]]] = None,
        tool_choice: str = "auto",
    ) -> Any:
        """
        Hàm cốt lõi: Gọi LLM với cơ chế tự động đổi key khi gặp lỗi Quota hoặc Key lỗi.
        """
        max_attempts = max(len(self.key_manager.keys), 5)
        attempts = 0
        while attempts < max_attempts:
            try:
                current_key = await self.key_manager.rotate()
            except ValueError as val_err:
                Logger.error(f"No keys left in KeyManager: {val_err}")
                break

            llm = self._get_llm_instance(current_key)
            Logger.info("Current key: ..." + current_key[-6:])

            # Bind tools nếu có
            if tools:
                llm = llm.bind_tools(tools)

            if response_schema:
                final_llm = self._bind_response_schema(llm, response_schema)
            else:
                final_llm = llm

            try:
                # Thực thi
                return await final_llm.ainvoke(messages)

            except (ClientError, ServerError) as e:
                err_msg_lower = str(e.message).lower() if hasattr(e, 'message') else str(e).lower()
                is_invalid_key = False
                if getattr(e, 'code', None) == 400 and ("api_key_invalid" in err_msg_lower or "api key not found" in err_msg_lower or "expired" in err_msg_lower or "not found" in err_msg_lower):
                    is_invalid_key = True

                if is_invalid_key:
                    Logger.error(f"❌ Gemini API Key không hợp lệ/hết hạn: ...{current_key[-6:]}. Loại bỏ key này.")
                    await self.key_manager.remove_key(current_key)
                    attempts += 1
                    continue

                code = getattr(e, 'code', None)
                if code in (429, 503) or "RESOURCE_EXHAUSTED" in str(e.message) or "service unavailable" in err_msg_lower or "temporary" in err_msg_lower:
                    attempts += 1
                    Logger.warning(f"⚠️ Gemini Error (Code {code}). Đang đổi Key... Msg: {e.message}")
                    await asyncio.sleep(1) 
                    continue
                else:
                    # Lỗi khác (400, 401...) thì ném ra luôn
                    Logger.error(f"❌ Client/ServerError khác (Code {code}): {e.message}")
                    raise e

            # --- BẮT LỖI CŨ (SDK google-api-core) ---
            except (ResourceExhausted, TooManyRequests) as e:
                attempts += 1
                Logger.warning(f"⚠️ Hết Quota (Legacy Error). Đang đổi Key...")
                await asyncio.sleep(1)
                continue

            # --- BẮT LỖI CHUNG ---
            except Exception as e:
                error_str = str(e).lower()
                if "api_key_invalid" in error_str or "api key not found" in error_str or "key not found" in error_str:
                    Logger.error(f"❌ Gemini API Key không hợp lệ/hết hạn (Exception): ...{current_key[-6:]}. Loại bỏ key này.")
                    await self.key_manager.remove_key(current_key)
                    attempts += 1
                    continue

                if "429" in error_str or "quota" in error_str or "503" in error_str or "service unavailable" in error_str or "temporary" in error_str:
                    attempts += 1
                    Logger.warning(f"⚠️ Gemini Error (Exception Detect: {e}). Đang đổi Key...")
                    await asyncio.sleep(1)
                    continue
                Logger.error(f"❌ LLM Error không xác định: {e}")
                raise e
        Logger.error("🚨 TẤT CẢ KEY GEMINI ĐỀU HẾT QUOTA HOẶC BỊ LỖI. CHUYỂN SANG BACKUP MODEL.")
        return await self._invoke_backup(messages, tools, response_schema, tool_choice)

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

        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=self._build_content(user_prompt)))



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
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=self._build_content(user_prompt)))

        max_attempts = max(len(self.key_manager.keys), 5)
        attempts = 0
        gemini_success = False

        # 1. Thử Stream với Gemini (Rotate Key)
        while attempts < max_attempts:
            try:
                current_key = await self.key_manager.rotate()
            except ValueError as val_err:
                Logger.error(f"No keys left in KeyManager: {val_err}")
                break

            llm = self._get_llm_instance(current_key)
            Logger.info("Current key: ..." + current_key[-6:])
            
            try:
                # Test connection bằng cách stream chunk đầu tiên
                async for chunk in llm.astream(messages):
                    content = getattr(chunk, "content", None)
                    if content:
                        yield content
                        gemini_success = True
                
                if gemini_success:
                    return # Thành công, thoát hàm

                # Nếu stream rỗng (hiếm gặp) coi như xong
                return 

            except (ClientError, ServerError, ResourceExhausted, TooManyRequests) as e:
                err_msg_lower = str(e.message).lower() if hasattr(e, 'message') else str(e).lower()
                is_invalid_key = False
                if getattr(e, 'code', None) == 400 and ("api_key_invalid" in err_msg_lower or "api key not found" in err_msg_lower or "expired" in err_msg_lower or "not found" in err_msg_lower):
                    is_invalid_key = True

                if is_invalid_key:
                    Logger.error(f"❌ Gemini API Key không hợp lệ/hết hạn: ...{current_key[-6:]}. Loại bỏ key này.")
                    await self.key_manager.remove_key(current_key)
                    attempts += 1
                    continue

                is_retryable_error = False
                code = getattr(e, 'code', None)
                if code in (429, 503) or "RESOURCE_EXHAUSTED" in str(e) or "quota" in err_msg_lower or "service unavailable" in err_msg_lower or "temporary" in err_msg_lower:
                    is_retryable_error = True
                
                if is_retryable_error:
                    attempts += 1
                    Logger.warning(f"⚠️ Gemini Stream Fail (Code {code}). Trying next...")
                    await asyncio.sleep(1)
                    continue
                else:
                    raise e
            except Exception as e:
                 error_str = str(e).lower()
                 if "api_key_invalid" in error_str or "api key not found" in error_str or "key not found" in error_str:
                     Logger.error(f"❌ Gemini API Key không hợp lệ/hết hạn (Exception): ...{current_key[-6:]}. Loại bỏ key này.")
                     await self.key_manager.remove_key(current_key)
                     attempts += 1
                     continue

                 if "429" in error_str or "quota" in error_str or "503" in error_str or "service unavailable" in error_str or "temporary" in error_str: 
                      attempts += 1
                      await asyncio.sleep(1)
                      continue
                 raise e

        # 2. Nếu Gemini chết hết -> Stream bằng Backup
        if not gemini_success:
            Logger.warning("🚨 Stream: Gemini exhausted. Switching to Backup Stream...")
            try:
                # Inject instruction to backup messages
                backup_messages = []
                has_system = False
                no_reasoning_inst = "\nIMPORTANT: Do not output any thinking process, reasoning steps, or thoughts. Do not use <think> tags. Answer directly."
                for msg in messages:
                    if isinstance(msg, SystemMessage):
                        new_content = msg.content + no_reasoning_inst
                        backup_messages.append(SystemMessage(content=new_content))
                        has_system = True
                    else:
                        backup_messages.append(msg)
                if not has_system:
                    backup_messages.insert(0, SystemMessage(content=no_reasoning_inst.strip()))

                backup_llm = getattr(self.backup_agent, "model", None)

                if backup_llm is not None:
                    async def raw_stream():
                        async for chunk in backup_llm.astream(backup_messages):
                            content = getattr(chunk, "content", None)
                            if content:
                                yield content

                    async for chunk in filter_thinking_stream(raw_stream()):
                        yield chunk
                else:
                    # Best-effort: try backup agent streaming method (may expect prompts)
                    try:
                        async def raw_stream_fallback():
                            async for chunk in self.backup_agent.astream_generate(
                                system_prompt=None, user_prompt=backup_messages
                            ):
                                content = getattr(chunk, "content", None)
                                if content:
                                    yield content

                        async for chunk in filter_thinking_stream(raw_stream_fallback()):
                            yield chunk
                    except Exception:
                        raise
            except Exception as e:
                Logger.error(f"❌ Backup Stream Error: {e}")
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
        # f"Người dùng 4: Hãy cho biết một năm có mấy tháng.",
        # f"Người dùng 1: Hãy viết một slogan ngắn gọn, chỉ trả về câu slogan thôi.",
        # f"Người dùng 2: Hãy cho biết hôm nay là ngày mấy.",
        # f"Người dùng 3: Hãy viết giúp tôi một câu cảm thán.",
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
