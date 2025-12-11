import httpx
import os
import socket
import asyncio
from dataclasses import dataclass
from loguru import logger


def _get_pronunciation_api_url() -> str:
    """
    Get Pronunciation API URL, auto-detect if running in Docker or locally
    """
    # Check environment variables first
    if os.getenv("PRONUNCIATION_API_URL"):
        return os.getenv("PRONUNCIATION_API_URL")
    if os.getenv("AI_PRONUNCIATION_URL"):
        return os.getenv("AI_PRONUNCIATION_URL")
    
    # Auto-detect: try to resolve 'ai-pronunciation' hostname
    # If it fails, we're probably running outside Docker
    try:
        socket.gethostbyname("ai-pronunciation")
        # Can resolve, we're in Docker network
        return "http://ai-pronunciation:8001"
    except socket.gaierror:
        # Cannot resolve, running outside Docker
        return "http://localhost:8001"

# Get Pronunciation API URL from environment or use default
PRONUNCIATION_API_URL = _get_pronunciation_api_url()

@dataclass 
class PronunciationInferenceResponse:
    success: bool
    status: str
    message: str
    errors: dict
    overall_score: float
    audio_urls: dict

async def pronunciation_inference(audio_data: bytes, transcript: str, language: str = "en") -> PronunciationInferenceResponse:
    """
    Call Pronunciation API để assess pronunciation từ audio bytes
    
    Args:
        audio_data: Audio data as bytes (WAV format)
        transcript: User's transcript (raw, not corrected)
        language: Language code (default: en)
    
    Returns:
        PronunciationInferenceResponse with assessment results
    """
    logger.info(f"Calling Pronunciation API at {PRONUNCIATION_API_URL}/assess")
    logger.info(f"Audio size: {len(audio_data)} bytes")
    logger.info(f"Transcript: {transcript}")
    
    try:
        # Tăng timeout và thêm retry logic
        timeout = httpx.Timeout(300.0, connect=60.0)  # 5 phút timeout, 1 phút connect
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            files = {'audio': ('audio.wav', audio_data, 'audio/wav')}
            data = {
                'transcript': transcript,
                'language': language
            }
            
            logger.info("Sending request to Pronunciation API...")
            response = await client.post(
                f"{PRONUNCIATION_API_URL}/assess",
                files=files,
                data=data
            )
            logger.info(f"Pronunciation API response status: {response.status_code}")
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Pronunciation API returned: success={result.get('success')}, score={result.get('overall_score')}, audio_urls={len(result.get('audio_urls', {}))}")
            
            return PronunciationInferenceResponse(
                success=result.get("success", False),
                status=result.get("status", "error"),
                message=result.get("message", ""),
                errors=result.get("errors", {}),
                overall_score=result.get("overall_score", 0.0),
                audio_urls=result.get("audio_urls", {})
            )
            
    except httpx.ConnectError as e:
        logger.error(f"Pronunciation API connection error: {e}")
        logger.error("Possible causes: API not running or wrong URL")
        raise
    except httpx.TimeoutException as e:
        logger.error(f"Pronunciation API timeout: {e}")
        logger.error("Possible causes: Audio too long or API processing too slow")
        raise
    except httpx.ReadError as e:
        logger.error(f"Pronunciation API read error: {e}")
        logger.error("Possible causes: Server crashed, out of memory, or connection interrupted")
        raise
    except Exception as e:
        logger.error(f"Pronunciation API error: {e}", exc_info=True)
        raise

async def pronunciation_inference_from_file(file_path: str, transcript: str, language: str = "en") -> PronunciationInferenceResponse:
    """
    Call Pronunciation API để assess pronunciation từ file path
    
    Args:
        file_path: Path to audio file
        transcript: User's transcript (raw, not corrected)
        language: Language code (default: en)
    
    Returns:
        PronunciationInferenceResponse with assessment results
    """
    logger.info(f"Reading audio file: {file_path}")
    with open(file_path, "rb") as f:
        audio_data = f.read()
    
    logger.info(f"Audio file size: {len(audio_data)} bytes ({len(audio_data)/1024/1024:.2f} MB)")
    
    return await pronunciation_inference(audio_data, transcript, language)

if __name__ == "__main__":
    async def test():
        result = await pronunciation_inference_from_file(
            "/home/nguyenhuynh/Documents/english-ai/ai/audio/chatterbox_long/long_pa_1.wav",
            transcript="tell me a funny story"
        )
        print(result)
    asyncio.run(test())