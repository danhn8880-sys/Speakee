"""
Redis Schemas - Schemas cho dữ liệu lưu trong Redis
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ChatMessage(BaseModel):
    """Message trong conversation history"""

    role: str  # "ai" | "user"
    content: str
    timestamp: datetime
    audio_url: Optional[str] = None


class ConversationMessage(BaseModel):
    """
    Message cho Redis Queue - Worker sẽ consume để scoring và lưu trữ

    Publish khi:
    - User nói xong và AI đã response
    """

    session_id: int
    user_audio_b64: Optional[str] = None  # Base64 encoded user audio
    user_text: Optional[str] = None
    ai_audio_b64: Optional[str] = None  # Base64 encoded AI audio
    ai_text: Optional[str] = None
    timestamp: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class SessionCacheData(BaseModel):
    """
    Session state được cache trong Redis

    Dùng để:
    - Track last_active cho session resume flow
    - Track WebSocket connection status
    - Track conversation started state
    """

    session_id: int
    scenario_id: Optional[int] = None
    user_id: Optional[int] = None
    websocket_connected: bool = False
    last_active: datetime
    conversation_started: bool = False

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class ScenarioCacheData(BaseModel):
    """Scenario data được cache để tránh query DB lặp lại"""

    scenario_id: int
    title: Optional[str] = None
    ai_role: Optional[str] = None
    user_role: Optional[str] = None
    extra_description: Optional[str] = None
    expected_result: Optional[list] = None
