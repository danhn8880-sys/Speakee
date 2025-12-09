from pydantic import BaseModel, field_validator

class UserScoreRequest(BaseModel):
    sentence_id  : int
    pronunciation_score : float
    fluency_score : float
    accuracy_score : float
    lexical_score : float
    @field_validator("pronunciation_score", "fluency_score", "accuracy_score", "lexical_score")
    def validate_score(cls, v, field):
        if not (0 <= v <= 10):
            raise ValueError("Each score must be between 0 and 10")
        return v

class UserScoreResponse(BaseModel):
    id : int
    sentence_id  : int
    pronunciation_score : float
    fluency_score : float
    accuracy_score : float
    lexical_score : float
