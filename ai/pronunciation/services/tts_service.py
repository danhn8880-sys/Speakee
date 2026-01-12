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
            "http://localhost:8000/tts"  # Default cho local development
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
                
        except httpx.HTTPError as e:
            logger.error("TTS API HTTP error: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            return False
        except OSError as e:
            logger.error("File I/O error: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            return False
        except Exception as e:
            logger.error("TTS API unexpected error: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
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
    
    async def synthesize_single_word(
        self,
        word: str,
        output_path: str,
        speed: float = 0.9
    ) -> bool:
        """
        Chuyển một từ đơn thành audio file với chất lượng cao
        
        Sử dụng endpoint /synthesize-word để tối ưu cho pronunciation practice:
        - Audio sạch, chỉ chứa từ cần phát âm
        - Độ rõ ràng cao phù hợp cho học tập
        
        Args:
            word: Từ cần phát âm
            output_path: Path để lưu audio file
            speed: Tốc độ phát âm (mặc định: 0.9 cho rõ ràng)
            
        Returns:
            True nếu thành công, False nếu failed
        """
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                # Sử dụng endpoint /synthesize-word
                data = {
                    'word': word,
                    'speed': speed
                }
                
                response = await client.post(
                    f"{self.tts_api_url}/synthesize-word",
                    data=data
                )
                response.raise_for_status()
                
                # Lưu audio file
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                
                logger.info(f"✓ TTS word audio saved to: {output_path}")
                return True
                
        except httpx.HTTPError as e:
            logger.error("TTS API HTTP error: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            return False
        except OSError as e:
            logger.error("File I/O error: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            return False
        except Exception as e:
            logger.error("TTS API unexpected error: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            return False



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
