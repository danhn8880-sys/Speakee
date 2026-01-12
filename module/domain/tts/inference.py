import asyncio
import os
import httpx
import socket
from loguru import logger


def _get_tts_api_url() -> str:
    """
    Get TTS API URL, auto-detect if running in Docker or locally
    """
    # Check environment variables first
    if os.getenv("TTS_API_URL"):
        return os.getenv("TTS_API_URL")
    if os.getenv("AI_TTS_URL"):
        return os.getenv("AI_TTS_URL")

    # Auto-detect: try to resolve 'ai-orchestrator' hostname
    # If it fails, we're probably running outside Docker
    try:
        socket.gethostbyname("ai-orchestrator")
        # Can resolve, we're in Docker network
        return "http://ai-orchestrator:8000/tts"
    except socket.gaierror:
        # Cannot resolve, running outside Docker
        return "http://localhost:5056/tts"


# Get TTS API URL from environment or use default
TTS_API_URL = _get_tts_api_url()


async def get_speech_from_text(text: str, format: str = "wav") -> bytes:
    """
    Call TTS API để generate speech từ text

    Args:
        text: Text to convert to speech
        format: Audio format (wav, mp3, etc.)

    Returns:
        Audio data as bytes
    """

    logger.info(
        f"Calling TTS API at {TTS_API_URL}/synthesize with text length: {len(text)}"
    )
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{TTS_API_URL}/synthesize", data={"text": text, "format": format}
            )
            logger.info(f"TTS API response status: {response.status_code}")
            response.raise_for_status()
            logger.info(f"TTS API returned {len(response.content)} bytes")
            return response.content
    except httpx.ConnectError as e:
        logger.error(f"TTS API connection error: {e}")
        raise
    except httpx.TimeoutException as e:
        logger.error(f"TTS API timeout: {e}")
        raise
    except Exception as e:
        logger.error(f"TTS API error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    result = asyncio.run(get_speech_from_text("to"))
    # Phát ra âm thanh từ thiết bị
    with open("test.wav", "wb") as f:
        f.write(result)
