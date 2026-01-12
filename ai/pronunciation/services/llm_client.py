"""
LLM Client cho Pronunciation Service
Sử dụng LangChain để gọi Qwen model
"""
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from loguru import logger


class LLMClient:
    """
    Simple LLM client để gọi Qwen model cho grammar correction
    """
    
    def __init__(
        self,
        model: str = "Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
        base_url: str = "https://llm.bkhightech.net/v1",
        api_key: str = "sk-vllm-bkhightech",
        temperature: float = 0.1,
        max_completion_tokens: int = 500,
        timeout: int = 30,
    ):
        self.model = ChatOpenAI(
            model=model,
            base_url=base_url,
            api_key=api_key,
            temperature=temperature,
            max_completion_tokens=max_completion_tokens,
            default_headers={"User-Agent": "Mozilla/5.0"},
            timeout=timeout,
        )
    
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> str:
        """
        Generate response from LLM
        
        Args:
            system_prompt: System instruction
            user_prompt: User input
            
        Returns:
            Generated text
        """
        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            response = await self.model.ainvoke(messages)
            
            # Extract content
            if hasattr(response, 'content'):
                return response.content.strip()
            return str(response).strip()
            
        except Exception as e:
            logger.error("LLM generation error: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            raise


if __name__ == "__main__":
    import asyncio
    
    async def test():
        client = LLMClient()
        
        result = await client.generate(
            system_prompt="You are a helpful assistant.",
            user_prompt="Correct this: i go too school yesterday"
        )
        
        print(f"Result: {result}")
    
    asyncio.run(test())
