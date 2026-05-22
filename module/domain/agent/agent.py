from typing import Any, AsyncIterator, Dict, List, Optional, Union, Type
import re
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from pydantic import BaseModel
from settings import settings


def filter_thinking_text(text: str) -> str:
    return re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL | re.IGNORECASE).strip()


async def filter_thinking_stream(stream: AsyncIterator[str]) -> AsyncIterator[str]:
    buffer = ""
    in_thinking = False
    async for chunk in stream:
        buffer += chunk
        while True:
            if not in_thinking:
                idx = buffer.find("<think>")
                if idx != -1:
                    if idx > 0:
                        yield buffer[:idx]
                    buffer = buffer[idx + 7:]
                    in_thinking = True
                else:
                    prefix_match = False
                    for i in range(1, 7):
                        if buffer.endswith("<think>"[:i]):
                            yield buffer[:-i]
                            buffer = buffer[-i:]
                            prefix_match = True
                            break
                    if not prefix_match:
                        yield buffer
                        buffer = ""
                    break
            else:
                idx = buffer.find("</think>")
                if idx != -1:
                    buffer = buffer[idx + 8:]
                    in_thinking = False
                else:
                    prefix_match = False
                    for i in range(1, 8):
                        if buffer.endswith("</think>"[:i]):
                            buffer = buffer[-i:]
                            prefix_match = True
                            break
                    if not prefix_match:
                        buffer = ""
                    break
    if not in_thinking and buffer:
        yield buffer



class Agent:
    def __init__(
        self,
        model: str = None,
        base_url: str = None,
        api_key: str = None,
        temperature: float = 0,
        max_completion_tokens: Optional[int] = None,
        default_headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = 300,
    ) -> None:
        self.model = ChatOpenAI(
            model=model or settings.BK_LLM_MODEL,
            base_url=base_url or settings.BK_LLM_BASE_URL,
            api_key=api_key or settings.BK_API_KEY,
            temperature=temperature,
            max_completion_tokens=max_completion_tokens,
            default_headers={"User-Agent": "Mozilla/5.0"},
            timeout=timeout,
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
        # Injected instructions to disable reasoning/thinking process
        no_reasoning_inst = "\nIMPORTANT: Do not output any thinking process, reasoning steps, or thoughts. Do not use <think> tags. Answer directly."
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt + no_reasoning_inst))
        else:
            messages.append(SystemMessage(content=no_reasoning_inst.strip()))
        messages.append(HumanMessage(content=self._build_content(user_prompt)))

        # Không apply schema trong pha tool
        llm = self.model
        if tools:
            llm = llm.bind_tools(tools)

        # Nếu không có tools: gọi 1 phát với schema (nếu có)
        if not tools:
            final_llm = self._bind_response_schema(llm, response_schema)
            resp = await final_llm.ainvoke(messages)
            if not response_schema:
                if hasattr(resp, "content") and isinstance(resp.content, str):
                    resp.content = filter_thinking_text(resp.content)
                elif isinstance(resp, str):
                    resp = filter_thinking_text(resp)
            return resp if response_schema else getattr(resp, "content", resp)

        # Có tools: loop thực thi tool -> gửi ToolMessage -> lặp đến khi hết tool_calls
        history: List[Any] = messages[:]
        ai_msg = await llm.ainvoke(history)
        history.append(ai_msg)

        rounds = 0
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
                            name=name or "unknown",
                            tool_call_id=tool_id,
                        )
                    )
                    continue
                try:
                    if hasattr(tool_obj, "ainvoke"):
                        result = await tool_obj.ainvoke(args)
                    elif hasattr(tool_obj, "invoke"):
                        result = tool_obj.invoke(args)
                    else:
                        result = tool_obj(**args)
                except Exception as e:
                    result = f"Tool execution error: {e}"
                tool_msgs.append(
                    ToolMessage(content=str(result), name=name, tool_call_id=tool_id)
                )

            history.extend(tool_msgs)
            ai_msg = await llm.ainvoke(history)
            history.append(ai_msg)
            rounds += 1

        # Pha cuối: áp dụng schema để sinh câu trả lời cuối cùng (không tool)
        final_llm = self._bind_response_schema(self.model, response_schema)
        final_llm = final_llm.bind(tool_choice="none")
        final = await final_llm.ainvoke(history)
        if not response_schema:
            if hasattr(final, "content") and isinstance(final.content, str):
                final.content = filter_thinking_text(final.content)
            elif isinstance(final, str):
                final = filter_thinking_text(final)
        return final if response_schema else getattr(final, "content", final)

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
        # Injected instructions to disable reasoning/thinking process
        no_reasoning_inst = "\nIMPORTANT: Do not output any thinking process, reasoning steps, or thoughts. Do not use <think> tags. Answer directly."
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt + no_reasoning_inst))
        else:
            messages.append(SystemMessage(content=no_reasoning_inst.strip()))
        messages.append(HumanMessage(content=self._build_content(user_prompt)))

        async def raw_stream():
            async for chunk in self.model.astream(messages):
                content = getattr(chunk, "content", None)
                if content:
                    yield content

        async def filter_thinking_gen():
            async for chunk in filter_thinking_stream(raw_stream()):
                yield chunk

        async for chunk in filter_thinking_gen():
            yield chunk


import datetime
from langchain_core.tools import tool
import asyncio


class ResponseFormat(BaseModel):
    answer: str
    question: str


@tool
def now_iso():
    """Get the current time in ISO format"""
    return datetime.datetime.now().isoformat()


async def main():
    client = Agent()

    res = await client.generate(
        system_prompt="Bạn là một trợ lý tư vấn viên hữu ích và chính xác.",
        user_prompt="Bây giờ là mấy giờ và ngày mấy?",
        response_schema=ResponseFormat,
        tools=[now_iso],
    )
    print(res)


if __name__ == "__main__":
    asyncio.run(main())
