import asyncio
import datetime
from typing import Any, AsyncIterator, Dict, List, Optional, Union, Type
from itertools import cycle

# LangChain & Google Imports
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel
from module.utils.log import setup_logger
from google.api_core.exceptions import ResourceExhausted

from settings import settings


logger = setup_logger(__name__)

class KeyManager:
    """Class quản lý việc xoay vòng API Key"""
    def __init__(self, keys: str):
        if not keys:
            logger.error('GEMINI_API_KEYS not found in .env')
            raise ValueError("GEMINI_API_KEYS not found in .env")
        
        self.keys = keys
        self._iterator = cycle(self.keys)
        self.current_key = next(self._iterator)
        logger.info(f"Loaded {len(self.keys)} API keys.")

    def rotate(self) -> str:
        """Chuyển sang key tiếp theo"""
        self.current_key = next(self._iterator)
        logger.warning(f"Rotating API Key.")
        return self.current_key

class Agent:
    def __init__(
        self,
        model: str = "gemini-2.5-flash", # Model mặc định của Gemini
        temperature: float = 0,
        max_completion_tokens: int = 7000,
        timeout: Optional[int] = 300,
    ) -> None:
        # Lấy keys từ env
        keys = settings.API_KEYS_LIST
        self.key_manager = KeyManager(keys)
        
        self.model_name = model
        self.temperature = temperature
        self.max_tokens = max_completion_tokens
        self.timeout = timeout
        self.cache_model = None

    def _get_llm_instance(self, api_key: str):
        """Tạo một instance LLM mới với key cụ thể"""
        return ChatGoogleGenerativeAI(
            model=self.model_name,
            google_api_key=api_key,
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
            request_timeout=self.timeout,
            # convert_system_message_to_human=True # Gộp system prompt với human prompt
        )

    @staticmethod
    def _build_content(
        user_prompt: Union[str, List[Dict[str, Any]]],
    ) -> List[Dict[str, Any]]:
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

    async def _ainvoke_with_retry(
        self, 
        messages: List[Any], 
        tools: Optional[List[Any]] = None,
        response_schema: Optional[Union[Type[BaseModel], Dict[str, Any]]] = None,
        tool_choice: str = "auto"
    ) -> Any:
        """
        Hàm cốt lõi: Gọi LLM với cơ chế tự động đổi key khi gặp lỗi Quota.
        """
        while True:
            if self.cache_model is None:
                self.cache_model = self._get_llm_instance(self.key_manager.current_key)
            llm = self.cache_model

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
            
            except ResourceExhausted:
                # Bắt lỗi hết quota từ Google
                logger.error("Resource Exhausted (Quota exceeded). Switching API key and retrying...")
                self.key_manager.rotate()
                self.cache_model = None
                continue
            
            except Exception as e:
                # Các lỗi khác (400, 500) thì throw luôn
                logger.error(f"LLM Error: {e}")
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
                getattr(t, "name", getattr(t, "name", None)) or getattr(t, "__name__", ""): t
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
                        tool_msgs.append(ToolMessage(content=f"Unknown tool: {name}", name=name, tool_call_id=tool_id))
                        continue
                    
                    try:
                        logger.info(f"Executing tool: {name}")
                        if hasattr(tool_obj, "ainvoke"):
                            result = await tool_obj.ainvoke(args)
                        elif hasattr(tool_obj, "invoke"):
                            result = tool_obj.invoke(args)
                        else:
                            result = tool_obj(**args)
                    except Exception as e:
                        result = f"Tool execution error: {e}"
                    
                    tool_msgs.append(ToolMessage(content=str(result), name=name, tool_call_id=tool_id))

                history.extend(tool_msgs)
                rounds += 1
                
                # Gọi lại LLM với lịch sử mới (bao gồm kết quả tool)
                ai_msg = await self._ainvoke_with_retry(history, tools=tools)
                history.append(ai_msg)
            
            # Cập nhật lại messages chính để chuẩn bị cho pha final response
            messages = history

        # --- Pha 2: Final Response (với Schema nếu có) ---
        # Gọi lần cuối (hoặc lần duy nhất nếu không có tools)
        final_response = await self._ainvoke_with_retry(messages, response_schema=response_schema)
        
        return final_response if response_schema else getattr(final_response, "content", final_response)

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

        # Logic retry cho stream hơi khác: nếu fail giữa chừng thì khó resume.
        # Ở đây ta retry khi bắt đầu stream (kết nối).
        while True:
            if self.cache_model is None:
                self.cache_model = self._get_llm_instance(self.key_manager.current_key)
            llm = self.cache_model
            try:
                async for chunk in llm.astream(messages):
                    content = getattr(chunk, "content", None)
                    if content:
                        yield content
                break # Thành công thì thoát loop
            except ResourceExhausted:
                logger.error("Quota exceeded during stream init. Rotating key...")
                self.key_manager.rotate()
                self.cache_model = None
                continue
            except Exception as e:
                logger.error(f"Stream Error: {e}")
                raise e

class ResponseFormat(BaseModel):
    answer: str
    question: str

@tool
def now_iso():
    """Get the current time in ISO format"""
    return datetime.datetime.now().isoformat()

async def main():
    client = Agent()

    try:
        res = await client.generate(
            system_prompt="Bạn là trợ lý hữu ích.",
            user_prompt="Bây giờ là mấy giờ?",
            response_schema=ResponseFormat,
            tools=[now_iso]
        )
        print("Result:", res)
    except Exception as e:
        print(f"Final Error (Expected if keys are fake): {e}")

if __name__ == "__main__":
    asyncio.run(main())