from pydantic import BaseModel
from typing import List, Optional


class WordPronunciation(BaseModel):
    word: str
    index: int  # Position in sentence
    is_error: bool
    ipa: Optional[str] = None  # Correct IPA for error words only
    audio_url: Optional[str] = None  # Audio URL for error words only


class PronunciationFeedback(BaseModel):
    score: float
    status: str  # "perfect" or "error"
    message: str
    words: List[WordPronunciation] = []  # All words with IPA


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


class VocabularyDetail(BaseModel):
    """Chi tiết từ vựng đã sử dụng"""

    word: str
    level: str  # "basic", "intermediate", "advanced"
    context: str  # Câu chứa từ này


class VocabularyFeedback(BaseModel):
    """Feedback về độ đa dạng và phong phú từ vựng"""

    score: float  # 0-100 điểm theo rubric
    range_level: (
        str  # "extremely_limited", "limited", "reasonable", "wide", "very_wide"
    )
    # topic_breadth: str  # "no_response", "basic_facts", "simple_facts", "diverse_facts", "very_diverse"
    precision_level: str  # "very_low", "low", "moderate", "high", "very_high"
    vocabulary_used: List[VocabularyDetail]  # Danh sách từ vựng đã sử dụng
    assessment: str  # Đánh giá chi tiết bằng tiếng Việt


class DevelopmentFeedback(BaseModel):
    """Feedback về sự phát triển ý tưởng và nội dung"""

    score: float  # 0-100
    response_relevance: float  # 0-10 (độ liên quan và phát triển ý tưởng)
    communication_maintenance: float  # 0-10 (khả năng duy trì hội thoại)
    idea_development_quality: float  # 0-10 (chất lượng phát triển ý tưởng)
    suggestions: List[str]  # Gợi ý cải thiện
