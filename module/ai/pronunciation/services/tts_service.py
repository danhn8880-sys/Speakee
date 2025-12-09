"""
TTS Service - Text-to-Speech service
"""
import os
import httpx
from typing import Optional
from loguru import logger


class TTSService:
    """Service để chuyển text thành audio thông qua TTS API"""
    
    def __init__(self, tts_api_url: Optional[str] = None):
        """
        Khởi tạo TTS Service
        
        Args:
            tts_api_url: URL của TTS API endpoint
        """
        # Đọc từ biến môi trường
        # Trong Docker: TTS_API_URL=http://ai-tts:8003
        # Local dev: TTS_API_URL=http://localhost:8003
        self.tts_api_url = tts_api_url or os.getenv(
            "TTS_API_URL",
            "http://localhost:8003"  # Default cho local development
        )
        logger.info(f"TTS API URL: {self.tts_api_url}")
    
    async def synthesize_text_to_audio(
        self, 
        text: str, 
        output_path: str,
        audio_format: str = "wav"
    ) -> bool:
        """
        Chuyển text thành audio file
        
        Args:
            text: Text cần chuyển thành audio
            output_path: Path để lưu audio file
            audio_format: Audio format (wav hoặc mp3)
            
        Returns:
            True nếu thành công, False nếu failed
        """
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                # TTS API sử dụng form data
                data = {
                    'text': text,
                    'format': audio_format
                }
                
                response = await client.post(
                    f"{self.tts_api_url}/synthesize",
                    data=data
                )
                response.raise_for_status()
                
                # Lưu audio file
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                
                logger.info(f"✓ TTS audio saved to: {output_path}")
                return True
                
        except Exception as e:
            logger.error("TTS API error: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            return False
    
    async def synthesize_words_to_audio(
        self,
        words: list[str],
        output_path: str,
        audio_format: str = "wav"
    ) -> bool:
        """
        Chuyển danh sách từ thành audio file
        
        Args:
            words: Danh sách các từ cần phát âm
            output_path: Path để lưu audio file
            audio_format: Audio format (wav hoặc mp3)
            
        Returns:
            True nếu thành công, False nếu failed
        """
        if not words:
            logger.warning("No words to synthesize")
            return False
        
        text = " ".join(words)
        return await self.synthesize_text_to_audio(text, output_path, audio_format)


if __name__ == "__main__":
    import asyncio
    
    async def test():
        service = TTSService()
        
        # Test synthesize
        success = await service.synthesize_text_to_audio(
            "Hello world",
            "/tmp/test_tts.wav"
        )
        print(f"Success: {success}")
    
    asyncio.run(test())
