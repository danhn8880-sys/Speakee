from datetime import date, datetime
from fastapi import APIRouter, Request, Query
from api.schema.api_response_schema import MessageResponse
from api.schema.session_schema import (
    StreakResponse,
    DailySummaryResponse,
    MonthlySummaryResponse,
    WeeklySummaryResponse,
)
from api.service import tracking_service

router = APIRouter(tags=["Tracking"])


@router.get("/daily/summary", response_model=MessageResponse[DailySummaryResponse])
def get_daily_summary(
    request: Request, date: date = Query(..., description="Date to track (YYYY-MM-DD)")
):
    return tracking_service.get_daily_summary(request.state.auth_id, date)


@router.get("/weekly/summary", response_model=MessageResponse[WeeklySummaryResponse])
def get_weekly_summary(
    request: Request, date: date = Query(..., description="Date to track (YYYY-MM-DD)")
):
    return tracking_service.get_weekly_summary(request.state.auth_id, date)


@router.get("/monthly/summary", response_model=MessageResponse[MonthlySummaryResponse])
def get_monthly_summary(
    request: Request,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000),
):
    return tracking_service.get_monthly_summary(request.state.auth_id, month, year)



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
