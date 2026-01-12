"""
Transcript Service - Tự động tạo transcript từ audio
"""
import os
import httpx
from typing import Optional
from loguru import logger
from ai.pronunciation.services.llm_client import LLMClient


class TranscriptService:
    """Service để tạo transcript từ audio thông qua STT và Grammar Correction"""
    
    # Grammar correction prompt
    GRAMMAR_SYSTEM_PROMPT = """You are a professional English grammar correction assistant.

Your task:
1. Correct grammar, spelling, and punctuation errors
2. Keep the original meaning and tone
3. Do NOT add extra information
4. Return ONLY the corrected sentence
5. If a word is potentially a pronunciation error of a similar-sounding word, try to keep the phonetic intention.

Examples:
- Input: "i go to school yesterday"
- Output: "I went to school yesterday."

- Input: "she don't like him"
- Output: "She doesn't like him."
"""
    
    def __init__(self, stt_api_url: Optional[str] = None):
        # Đọc từ biến môi trường
        # Trong Docker: STT_API_URL=http://ai-stt:8002
        # Local dev: STT_API_URL=http://localhost:8002
        self.stt_api_url = stt_api_url or os.getenv(
            "STT_API_URL",
            "http://localhost:8002"  # Default cho local development
        )
        logger.info(f"STT API URL: {self.stt_api_url}")
        
        # Khởi tạo LLM client riêng
        self.llm_client = LLMClient(
            temperature=0.1,
            max_completion_tokens=500,
            timeout=30
        )
    
    async def get_transcript_from_audio(
        self, 
        audio_path: str,
        language: str = "en"
    ) -> Optional[str]:
        """
        Tạo transcript từ audio file
        
        Flow:
        1. Audio -> STT API -> raw_text
        2. raw_text -> LLM Qwen -> corrected_text
        3. Return corrected_text
        
        Args:
            audio_path: Path to audio file
            language: Language code (default: en)
            
        Returns:
            Corrected transcript or None if failed
        """
        try:
            # Step 1: STT - Audio to text
            logger.info(f"🎤 [1/2] Calling STT API to transcribe audio...")
            raw_text = await self._call_stt_api(audio_path, language)
            
            if not raw_text:
                logger.error("STT returned empty text")
                return None
            
            logger.info(f"STT result: {raw_text}")
            
            # Step 2: Grammar correction với LLM Qwen
            logger.info(f"📝 [2/2] Correcting grammar with LLM Qwen...")
            corrected_text = await self.correct_grammar(raw_text)
            
            if not corrected_text:
                logger.warning("Grammar correction failed, using raw text")
                return raw_text
            
            logger.info(f"✓ Corrected text: {corrected_text}")
            
            return corrected_text
            
        except Exception as e:
            logger.error("Error creating transcript: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            return None
    
    async def correct_grammar(self, text: str) -> Optional[str]:
        """
        Sử dụng LLM Qwen để sửa lỗi ngữ pháp
        
        Args:
            text: Raw text từ STT
            
        Returns:
            Corrected text hoặc None nếu failed
        """
        try:
            user_prompt = f"Correct this text: {text}"
            
            corrected = await self.llm_client.generate(
                system_prompt=self.GRAMMAR_SYSTEM_PROMPT,
                user_prompt=user_prompt
            )
            
            logger.info(f"Grammar correction: {corrected}")

            return corrected.strip()
            
        except Exception as e:
            logger.error("Grammar correction error: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            # Fallback: return text gốc nếu LLM fail
            return text


if __name__ == "__main__":
    import asyncio
    
    async def test():
        service = TranscriptService()
        
        # Test grammar correction only
        result = await service.correct_grammar("i go to school yesterday")
        print(f"Corrected: {result}")
    
    asyncio.run(test())
