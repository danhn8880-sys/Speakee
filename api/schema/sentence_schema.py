from datetime import datetime
from pydantic import BaseModel
from typing import Optional, List

from module.schema.feedback import (
    PronunciationFeedback,
    FluencyFeedback,
    AccuracyFeedback,
    DevelopmentFeedback,
    VocabularyFeedback,
)


class MessageContent(BaseModel):
    """Message content with text and audio URL"""

    content: str
    audio_url: Optional[str] = None


class SentenceRequest(BaseModel):
    """Request to create/update a sentence in a session"""

    session_id: int
    user_content: Optional[MessageContent] = None  # Single user message
    ai_content: Optional[List[MessageContent]] = None  # List of AI messages


class SentenceResponse(BaseModel):
    """Response for a sentence record"""

    id: int
    session_id: int
    user_content: Optional[dict] = None  # Message as dict: {content, audio_url}
    ai_content: Optional[List[dict]] = None  # List[Message] as list of dicts
    pronunciation_feedback: Optional[PronunciationFeedback] = None
    fluency_feedback: Optional[FluencyFeedback] = None
    accuracy_feedback: Optional[AccuracyFeedback] = None
    development_feedback: Optional[DevelopmentFeedback] = None
    vocabulary_feedback: Optional[VocabularyFeedback] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
