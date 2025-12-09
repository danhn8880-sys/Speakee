import asyncio
from pydantic import BaseModel
from loguru import logger
import time
from module.domain.agent.client_langchain import LangChainClient
from module.domain.historymanager.summarizer_base import SummarizerBase

SUMMARIZE_SYSTEM_PROMPT = """
You are a professional AI assistant, tasked with summarizing long texts
provided by the user. Your summary must be in English.

Your goal is to be concise, but you **must preserve key details** such as:
- Proper nouns (names of people, organizations, locations).
- Specific numbers, dates, or technical terms.

Focus on the main ideas and return a concise, accurate summary.
"""

SUMMARIZE_USER_PROMPT = """
Please summarize the main content of the following text in English.
Ensure all key details like names, places, and specific terms are retained.

--- ORIGINAL TEXT ---
{text_to_summarize}
--- END OF TEXT ---

Provide the summary in English.
"""

class SummaryResult(BaseModel):
    summary_text: str

class Summarizer(SummarizerBase):
    def __init__(self):
        super().__init__()
        self.llm_client = None
        
        try:
            self.llm_client = LangChainClient(
                model="Qwen/Qwen2.5-14B-Instruct-GPTQ-Int4",
                temperature=0.2,
                max_completion_tokens=800
            )
            logger.info("Initialized LangChainClient for summarization.")
        except Exception as e:
            logger.error(f"Failed to initialize LangChainClient: {e}", exc_info=True)

    async def _async_get_summary(self, text_to_summarize: str) -> SummaryResult:
        try:
            if self.llm_client is None:
                logger.error("LLM Client not initialized.")
                return SummaryResult(summary_text="Lỗi: LLM Client chưa được khởi tạo.")

            if not text_to_summarize:
                logger.info("No text provided to summarize.")
                return SummaryResult(summary_text="Lỗi: Không có văn bản đầu vào.")
            
            logger.info(f"Đang tóm tắt văn bản (dài {len(text_to_summarize)} ký tự)...")

            user_prompt = SUMMARIZE_USER_PROMPT.format(text_to_summarize=text_to_summarize)
                    
            result = await self.llm_client.generate(
                system_prompt=SUMMARIZE_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                response_schema=SummaryResult
            )
            
            logger.info("Tóm tắt văn bản hoàn tất.")
            return result
            
        except Exception as e:
            logger.error(f"Tóm tắt văn bản thất bại (async): {e}", exc_info=True)
            return SummaryResult(summary_text="Lỗi hệ thống tóm tắt văn bản.")

    def get_summary(self, text_to_summarize: str, **kwargs) -> dict:
        try:
            if self.llm_client is None:
                logger.error("LLM Client chưa được khởi tạo. Không thể tóm tắt.")
                return {"summary_text": "Lỗi: LLM Client chưa được khởi tạo."}

            # Bắt đầu đo thời gian (thay thế cho logic load_model)
            start_time = time.time()
            logger.info("Bắt đầu gọi LLM tóm tắt...")
            
            # Chạy hàm async từ bên trong hàm sync này
            result_pydantic = asyncio.run(
                self._async_get_summary(text_to_summarize)
            )
            
            end_time = time.time()
            logger.info(f"Tổng thời gian LLM tóm tắt: {end_time - start_time:.4f} giây")

            # Chuyển đổi Pydantic model sang dict để trả về
            if hasattr(result_pydantic, 'model_dump'):
                return result_pydantic.model_dump()
            else:
                return result_pydantic.dict() # Pydantic v1

        except Exception as e:
            logger.error(f"Lỗi trong get_summary (khi tóm tắt): {e}", exc_info=True)
            return {"summary_text": "Lỗi hệ thống tóm tắt văn bản."}