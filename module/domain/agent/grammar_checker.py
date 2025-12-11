import asyncio 
from typing import List, Optional
from pydantic import BaseModel
from module.domain.agent.agent import Agent
from loguru import logger
from module.domain.agent.prompt import grammar_system_prompt, grammar_user_prompt

class GrammarError(BaseModel):
    error_sentence: str
    correction: str
    explanation: List[str]  # List các lỗi ngắn gọn

class GrammarCheckResult(BaseModel):
    errors: List[GrammarError]

class GrammarChecker:
    def __init__(self):
        self.llm_client = Agent(
            model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
            temperature=0.1,  # Low temperature for consistency
            max_completion_tokens=3000
        )
    
    async def check_grammar(
        self,
        user_conversations: str,
    ) -> GrammarCheckResult:
        """
        Nhận một danh sách các câu nói của người dùng và kiểm tra ngữ pháp.
        
        Args:
            user_conversations: Một list các chuỗi (str), mỗi chuỗi là một lần nói của người dùng.
        
        Returns:
            Một đối tượng GrammarCheckResult.
        """
        try:
        
            # Call LLM
            logger.info(f"Kiểm tra ngữ pháp cho người dùng: {len(user_conversations)} đoạn...")
            
            # Nếu không có gì trả về chuỗi rỗng
            if not user_conversations:
                return GrammarCheckResult(errors=[])

            # Ghép list các câu nói thành một khối văn bản duy nhất để LLM dễ đọc
            conversation_text = "\n".join(f"- {line}" for line in user_conversations)

            user_prompt = grammar_user_prompt.format(conversation_text=conversation_text)
                
            result = await self.llm_client.generate(
                system_prompt=grammar_system_prompt,
                user_prompt=user_prompt,
                response_schema=GrammarCheckResult
            )
            
            logger.info(f"Kiểm tra ngữ pháp hoàn tất. Tìm thấy {len(result.errors)} lỗi.")
            
            return result
            
        except Exception as e:
            logger.error(f"Kiểm tra ngữ pháp thất bại: {e}", exc_info=True)
            return GrammarCheckResult(errors=[])
    
if __name__ == "__main__":
    
    # Dữ liệu hội thoại giả lập của người dùng
    conversation_history = [
        "I go to school yesterday.",
        "I wake on at 6 every morning.",
        "She don't like him.",
        "He plays football very good.",
        "I ate a apple after school.",
        "He takes a hour to do that exercise.",
        "I am interesting in this movie."
    ]
    
    async def main_test():
        checker = GrammarChecker()
        
        print(f"Đang kiểm tra {len(conversation_history)} dòng...")
        
        # Gọi hàm check
        response = await checker.check_grammar(conversation_history)
        
        # In kết quả
        if not response.errors:
            print("Không có lỗi!")
        else:
            print(f"Tìm thấy {len(response.errors)} lỗi:")
            for i, error in enumerate(response.errors, 1):
                print("---")
                print(f"Error #{i}:")
                print(f"  Original: {error.error_sentence}")
                print(f"  Corrected: {error.correction}")
                print(f"  Explanation: {error.explanation}")

    asyncio.run(main_test())