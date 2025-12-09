"""
Conversation Module - Xử lý conversation qua WebSocket (không dùng WebRTC)
"""

from .config import ConversationConfig, default_config
from .handler import ConversationHandler

__all__ = ["ConversationConfig", "default_config", "ConversationHandler"]

