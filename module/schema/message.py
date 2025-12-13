from pydantic import BaseModel

class Message(BaseModel):
    content: str
    audio_url: str