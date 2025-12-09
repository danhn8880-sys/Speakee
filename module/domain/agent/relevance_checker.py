from typing import Tuple, Optional
from pydantic import BaseModel
from module.ai.agent.client_langchain import LangChainClient
from module.utils.log import setup_logger
from module.ai.agent.prompt import checker_system_prompt, checker_user_prompt

logger = setup_logger(__name__)

class RelevanceCheckResult(BaseModel):
    is_relevant: bool
    feedback: Optional[str] = None
    reason: str

class RelevanceChecker:
    def __init__(self):
        self.llm_client = LangChainClient(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.1,  # Low temperature for consistency
            max_completion_tokens=500
        )
    
    async def check_relevance(
        self,
        ai_question: str,
        user_answer: str,
        context: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        Kiểm tra relevance của câu trả lời
        
        Returns:
            Tuple[bool, str]: (is_relevant, feedback_message)
        """
        try:
        
            # Call LLM
            logger.info(f"Checking relevance for answer: {user_answer[:50]}...")
            user_prompt = checker_user_prompt.format(ai_question=ai_question, user_answer=user_answer)

            if context:
                user_prompt = f"Context cuộc hội thoại:\n{context}\n\n{user_prompt}"
                
            result = await self.llm_client.generate(
                system_prompt=checker_system_prompt,
                user_prompt=user_prompt,
                response_schema=RelevanceCheckResult
            )
            
            # Log result
            logger.info(
                f"Relevance check: {result} "
            )
            
            # Return
            feedback = result.feedback if not result.is_relevant else ""
            return (result.is_relevant, feedback or "")
            
        except Exception as e:
            logger.error(f"Relevance check failed: {e}", exc_info=True)
            return (True, "")
    