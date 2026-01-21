from datetime import date, datetime
from fastapi import APIRouter, Request, Query
from api.schema.api_response_schema import MessageResponse
from api.schema.session_schema import (
    StreakResponse,
    CountTaskResponse,
    DurationSessionResponse,
    DailySessionListResponse,
    WeeklyTaskCountResponse,
    WeeklyScoreResponse,
    MonthlySummaryResponse,
)
from api.service import tracking_service

router = APIRouter(tags=["Tracking"])


@router.get("/tasks/count", response_model=MessageResponse[CountTaskResponse])
def get_daily_tasks_count(
    request: Request, date: date = Query(..., description="Date to track (YYYY-MM-DD)")
):
    return tracking_service.get_completed_tasks_count(request.state.auth_id, date)


@router.get("/duration/total", response_model=MessageResponse[DurationSessionResponse])
def get_daily_duration(
    request: Request, date: date = Query(..., description="Date to track (YYYY-MM-DD)")
):
    return tracking_service.get_total_duration(request.state.auth_id, date)


@router.get("/sessions/list", response_model=MessageResponse[DailySessionListResponse])
def get_daily_session_list(
    request: Request, date: date = Query(..., description="Date to track (YYYY-MM-DD)")
):
    return tracking_service.get_sessions_list_by_date(request.state.auth_id, date)
@router.get("/monthly/summary", response_model=MessageResponse[MonthlySummaryResponse])
def get_monthly_summary(
    request: Request,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000),
):
    return tracking_service.get_monthly_summary(request.state.auth_id, month, year)


@router.get("/tasks/weekly", response_model=MessageResponse[WeeklyTaskCountResponse])
def get_weekly_tasks(
    request: Request, date: date = Query(..., description="Date to track (YYYY-MM-DD)")
):
    return tracking_service.get_weekly_task_counts(request.state.auth_id, date)


@router.get("/scores/weekly", response_model=MessageResponse[WeeklyScoreResponse])
def get_weekly_scores(
    request: Request, date: date = Query(..., description="Date to track (YYYY-MM-DD)")
):
    return tracking_service.get_weekly_scores(request.state.auth_id, date)


@router.get("/streak", response_model=StreakResponse)
def get_monthly_streak(
    request: Request,
    month: int = Query(default=datetime.now().month, ge=1, le=12),
    year: int = Query(default=datetime.now().year, ge=2020),
):
    """
    Get number of streaks (unique days with sessions) in a specific month and year.
    """
    return tracking_service.get_monthly_streaks(request.state.auth_id, month, year)
