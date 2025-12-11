from pydantic import BaseModel
from typing import Dict, Optional


class PronunciationFeedback(BaseModel):
    score: float
    status: str  # "perfect" hoặc "error"
    message: str
    errors: Dict[str, str]  # {"WORD": "mô tả lỗi"}
    audio_urls: Dict[str, str] = {}  # {"WORD": "presigned_url"}


class FluencyFeedback(BaseModel):
    score: float
    total_silence_sec: float
    pause_ratio: float
    num_pauses: int


class GrammarErrorDetail(BaseModel):
    error_sentence: str
    correction: str
    explanation: list[str]  # List các lỗi ngắn gọn


class AccuracyFeedback(BaseModel):
    score: float
    grammar_errors: list[GrammarErrorDetail]
    num_grammar_errors: int
    word_error_rate: float
