from datetime import datetime, date
from typing import Optional, List, Literal

from pydantic import BaseModel


class UpdateSessionRequest(BaseModel):
    end_time: datetime


class SessionResponse(BaseModel):
    id: int
    scenario_id: int
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    completed_tasks: Optional[List[str]] = None


class SessionRequest(BaseModel):
    scenario_id: int
    start_time: Optional[datetime]
    end_time: Optional[datetime]


class SessionResumeInfo(BaseModel):
    """Info about a resumable session"""

    session_id: int
    scenario_id: int
    end_time: datetime
    can_resume: bool


class ChatHistoryItem(BaseModel):
    """Một message trong lịch sử hội thoại"""

    role: str  # 'ai' hoặc 'user'
    content: str
    audio_url: Optional[str] = None


class SessionInitResponse(BaseModel):
    """Response for session init endpoint"""

    status: str  # 'resumed', 'new', 'prompt_resume'
    session_id: Optional[int] = None
    message: str
    resume_info: Optional[SessionResumeInfo] = None
    history: Optional[List[ChatHistoryItem]] = None  # Lịch sử hội thoại khi resume


from module.schema.feedback import (
    PronunciationFeedback,
    FluencyFeedback,
    AccuracyFeedback,
    DevelopmentFeedback,
    VocabularyFeedback,
)


class SentenceDetail(BaseModel):
    id: int
    user_content: Optional[dict] = None  # Message as dict: {content, audio_url}
    ai_content: Optional[List[dict]] = None  # List[Message] as list of dicts
    pronunciation_feedback: Optional[PronunciationFeedback] = None
    fluency_feedback: Optional[FluencyFeedback] = None
    accuracy_feedback: Optional[AccuracyFeedback] = None
    development_feedback: Optional[DevelopmentFeedback] = None
    vocabulary_feedback: Optional[VocabularyFeedback] = None


class SessionFeedbackResponse(BaseModel):
    session_id: int
    scenario_id: int
    start_time: datetime
    end_time: Optional[datetime]

    # Aggregated scores
    overall_score: float = 0
    fluency_score: float = 0
    pronunciation_score: float = 0
    accuracy_score: float = 0
    development_score: float = 0
    vocabulary_score: float = 0

    fluency_comment: str
    pronunciation_comment: str
    accuracy_comment: str
    development_comment: str
    vocabulary_comment: str

    sentences: List[SentenceDetail]

    # Feedback processing status: completed or pending
    feedback_status: Literal["completed", "pending"] = "completed"


class ScenarioInfo(BaseModel):
    """Scenario information for session details"""

    id: int
    title: str
    img_url: Optional[str] = None
    ai_role: str
    user_role: str


class SessionWithDetailsResponse(BaseModel):
    """Session response with scenario details and overall score"""

    id: int
    scenario_id: Optional[int] = None
    start_time: Optional[datetime]
    end_time: Optional[datetime]

    # Scenario details
    scenario: Optional[ScenarioInfo] = None

    # Overall score (calculated from feedback)
    overall_score: Optional[float] = None

    # Completed tasks
    completed_tasks: Optional[List[str]] = None


class TrackingPoint(BaseModel):
    label: str  # e.g., "08:00", "2024-01-14", "January"
    count: int
    total_duration: float  # in minutes


class TrackingResponse(BaseModel):
    total_sessions: int
    total_duration: float  # in minutes
    chart_data: List[TrackingPoint]


class StreakMonthResponse(BaseModel):
    month: str  # Format: YYYY-MM
    streak_count: int


class MonthlyStreakResponse(BaseModel):
    months: List[StreakMonthResponse]


class StreakResponse(BaseModel):
    month: int
    year: int
    streak_count: int


class SessionSimpleStatsResponse(BaseModel):
    id: int
    start_time: Optional[datetime]
    duration: float
    completed_tasks_count: int
    scenario_name: Optional[str] = None
    total_tasks_count: int = 0


class DailySummaryResponse(BaseModel):
    date: date
    total_tasks_count: int
    total_duration_minutes: float
    sessions: List[SessionSimpleStatsResponse]


class DailyTaskCount(BaseModel):
    date: date
    day_name: str
    task_count: int


class WeeklyTaskCountResponse(BaseModel):
    week_start: date
    week_end: date
    daily_counts: List[DailyTaskCount]
    total_tasks_week: int


class DailyScore(BaseModel):
    date: date
    day_name: str
    fluency: float = 0.0
    vocabulary: float = 0.0
    pronunciation: float = 0.0
    accuracy: float = 0.0
    development: float = 0.0
    overall: float = 0.0
    session_count: int = 0


class WeeklyScoreResponse(BaseModel):
    week_start: date
    week_end: date
    daily_scores: List[DailyScore]
    average_overall_week: float


class DailyTaskStat(BaseModel):
    date: date
    completed_tasks_count: int


class MonthlySummaryResponse(BaseModel):
    daily_stats: List[DailyTaskStat]
    total_duration_hours: float
    average_monthly_score: float
    active_days: int


class DailyWeeklyStats(BaseModel):
    date: date
    day_name: str
    task_count: int
    fluency: Optional[float] = None
    vocabulary: Optional[float] = None
    pronunciation: Optional[float] = None
    accuracy: Optional[float] = None
    development: Optional[float] = None
    overall: Optional[float] = None
    session_count: int = 0


class WeeklySummaryResponse(BaseModel):
    week_start: date
    week_end: date
    daily_stats: List[DailyWeeklyStats]
    total_tasks_week: int
    average_overall_week: Optional[float] = None
