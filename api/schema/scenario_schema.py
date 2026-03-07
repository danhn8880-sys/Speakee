from pydantic import BaseModel
from typing import List, Optional


class ScenarioResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    title: str
    img_url: Optional[str] = None
    ai_role: str
    user_role: str
    extra_description: Optional[str] = None
    expected_result: Optional[List[str]] = []
    is_done: int = 0

    class Config:
        from_attributes = True


class ScenarioRequest(BaseModel):
    title: str
    ai_role: str
    user_role: str
    extra_description: Optional[str] = None
    expected_result: Optional[List[str]] = []

class ScenarioTypeResponse(BaseModel):
    id: int
    type_name: str

