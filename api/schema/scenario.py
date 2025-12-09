from enum import Enum
from pydantic import BaseModel
from typing import List

class ScenarioRole(str, Enum):
    BOSS = "BOSS"
    COLLEAGUE = "COLLEAGUE"
    INTERVIEWER = "INTERVIEWER"

class ScenarioCreateRequest(BaseModel):
    content: str
    language: str = "vi"

class QuestionSuggestion(BaseModel):
    question: str
    difficulty: str
    category: str

class VocabularyItem(BaseModel):
    term: str
    definition: str
    example: str

class ScenarioAnalysis(BaseModel):
    scenario_id: str
    context: dict
    suggested_role: ScenarioRole
    questions: List[QuestionSuggestion]
    sample_structures: List[str]
    vocabulary: List[VocabularyItem]