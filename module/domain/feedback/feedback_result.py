# module/domain/feedback/feedback_result.py

from pydantic import BaseModel
from module.schema.feedback import (
    PronunciationFeedback,
    AccuracyFeedback,
    DevelopmentFeedback,
    VocabularyFeedback,
)


class FeedbackResult(BaseModel):
    """Kết quả tổng hợp từ 4 feedbacks"""

    # Individual feedbacks (4 criteria)
    pronunciation: PronunciationFeedback
    accuracy: AccuracyFeedback
    development: DevelopmentFeedback
    vocabulary: VocabularyFeedback

    # Overall (normalized về thang 0-10, based on 4 criteria: pronunciation, accuracy, development, vocabulary)
    overall_score: float
    feedback_summary: str
