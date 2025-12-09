from datetime import datetime
from pydantic import BaseModel
from typing import Optional


class SentenceRequest(BaseModel):
    session_id  : int
    is_of_user : bool
    content : Optional[str]
    audio_url : Optional[str]
    time_stamp: Optional[datetime]

class SentenceResponse(BaseModel):
    id : int
    session_id  : int
    is_of_user : bool
    content : str
    audio_url : str
    time_stamp: datetime
