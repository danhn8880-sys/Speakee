import asyncio
import os
import httpx
import socket

def _get_stt_api_url() -> str:
    """
    Get STT API URL, auto-detect if running in Docker or locally
    """
    # Check environment variables first
    if os.getenv("STT_API_URL"):
        return os.getenv("STT_API_URL")
    if os.getenv("AI_STT_URL"):
        return os.getenv("AI_STT_URL")
    
    # Auto-detect: try to resolve 'ai-stt' hostname
    # If it fails, we're probably running outside Docker
    try:
        socket.gethostbyname("ai-stt")
        # Can resolve, we're in Docker network
        return "http://ai-stt:8002"
    except socket.gaierror:
        # Cannot resolve, running outside Docker
        return "http://localhost:8002"

# Get STT API URL from environment or use default
STT_API_URL = _get_stt_api_url()

async def stt_inference(audio_data: bytes) -> dict:
    """
    Call STT API với audio bytes
    
    Args:
        audio_data: Audio data as bytes (WAV format)
    
    Returns:
        Response dict from STT API
    """
    async with httpx.AsyncClient(timeout=60.0) as client:
        files = {'audio': ('audio.wav', audio_data, 'audio/wav')}
        data = {'language': 'en'}
        
        response = await client.post(
            f"{STT_API_URL}/transcribe",
            files=files,
            data=data
        )
        response.raise_for_status()
        return response.json()
    
async def stt_inference_from_file(file_path: str) -> dict:
    """
    Call STT API với file path
    
    Args:
        file_path: Path to audio file
    
    Returns:
        Response dict from STT API
    """
    async with httpx.AsyncClient(timeout=60.0) as client:
        with open(file_path, "rb") as f:
            files = {'audio': (os.path.basename(file_path), f, 'audio/wav')}
            data = {'language': 'en'}
            
            response = await client.post(
                f"{STT_API_URL}/transcribe",
                files=files,
                data=data
            )
            response.raise_for_status()
            return response.json()
    
if __name__ == "__main__":
    result = asyncio.run(stt_inference_from_file("/home/nguyenhuynh/Documents/english-ai/ai/audio/chatterbox_long/long_pa_1.wav"))
    print(result)