from typing import List, Optional

from pydantic import BaseModel
from schema.scenario import ScenarioRole


class MessageRequest(BaseModel):
    content: Optional[str]
    audio_base64: Optional[str]

class MessageResponse(BaseModel):
    ai_message: str
    audio_base64: Optional[str]
    is_relevant: bool
    feedback: Optional[str]
    token_usage: dict  # {'prompt': X, 'completion': Y}

class ConversationCreate(BaseModel):
    scenario_id: str
    role: ScenarioRole

class ConversationContext(BaseModel):
    system_prompt: str
    scenario_context: dict
    summary: Optional[str]
    recent_messages: List[dict]
    total_tokens: int