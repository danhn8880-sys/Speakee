"""
Conversation Configuration - Config cho WebSocket conversation (không dùng WebRTC)
"""
from typing import List, Dict, Any
from pydantic import BaseModel


class ConversationConfig(BaseModel):
    """Configuration cho WebSocket conversation"""
    
    # Audio settings
    audio_sample_rate: int = 16000  # Whisper yêu cầu 16kHz
    audio_channels: int = 1  # Mono
    audio_chunk_duration_ms: int = 30  # 30ms chunks
    
    # STT settings
    stt_min_audio_duration_s: float = 0.5  # Tối thiểu 0.5s audio mới gọi STT
    
    # TTS settings
    tts_chunk_size: int = 512  # Kích thước chunk cho streaming TTS
    
    # Session settings
    session_timeout_seconds: int = 3600  # 1 hour
    max_concurrent_sessions: int = 100
    
    # Backend API
    backend_api_url: str = "http://localhost:8000"
    backend_timeout_seconds: int = 10
    
    # Logging
    log_level: str = "INFO"


# Default config instance
default_config = ConversationConfig()

