from datetime import date, datetime
from fastapi import APIRouter, Request, Query
from api.schema.session_schema import TrackingResponse, StreakResponse
from api.service import tracking_service

router = APIRouter(tags=["Tracking"])


@router.get("/byday", response_model=TrackingResponse)
def get_tracking_by_day(
    request: Request, date: date = Query(..., description="Date to track (YYYY-MM-DD)")
):
    return tracking_service.get_tracking_by_day(request.state.auth_id, date)


@router.get("/byweek", response_model=TrackingResponse)
def get_tracking_by_week(
    request: Request,
    date: date = Query(..., description="Any date within the target week (YYYY-MM-DD)"),
):
    return tracking_service.get_tracking_by_week(request.state.auth_id, date)


@router.get("/bymonth", response_model=TrackingResponse)
def get_tracking_by_month(
    request: Request,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000),
):
    return tracking_service.get_tracking_by_month(request.state.auth_id, month, year)


@router.get("/byyear", response_model=TrackingResponse)
def get_tracking_by_year(request: Request, year: int = Query(..., ge=2000)):
    return tracking_service.get_tracking_by_year(request.state.auth_id, year)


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
