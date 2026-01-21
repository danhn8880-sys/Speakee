import calendar
from datetime import date, datetime, time, timedelta
from typing import Dict, List

from fastapi import HTTPException
from loguru import logger

from api.schema.api_response_schema import MessageResponse
from api.schema.diary_schema import StreakResponse
from api.schema.session_schema import TrackingPoint, TrackingResponse
from module.database.postgre.repository import (
    session_repository,
    user_repository,
)


def _get_user_id(auth_id: int) -> int:
    user_id = user_repository.get_user_id_by_auth_id(auth_id)
    if not user_id:
        raise HTTPException(status_code=404, detail="User not found")
    return user_id


def _calculate_duration(session) -> float:
    """Calculate session duration in minutes"""
    if not session.end_time or not session.start_time:
        return 0.0

    delta = session.end_time - session.start_time
    minutes = delta.total_seconds() / 60
    return round(max(0, minutes), 2)


def get_tracking_by_day(auth_id: int, target_date: date) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id

    # Range: Target date 00:00 to 23:59
    start_of_day = datetime.combine(target_date, time.min)
    end_of_day = datetime.combine(target_date, time.max)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_of_day, end_of_day
    )

    # Initialize buckets for 24 hours
    buckets: Dict[int, TrackingPoint] = {
        h: TrackingPoint(label=f"{h:02}:00", count=0, total_duration=0.0)
        for h in range(24)
    }

    total_sessions = 0
    total_duration = 0.0

    for session in sessions:
        if not session.start_time:
            continue

        hour = session.start_time.hour
        duration = _calculate_duration(session)

        buckets[hour].count += 1
        buckets[hour].total_duration += duration

        total_sessions += 1
        total_duration += duration

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=TrackingResponse(
            total_sessions=total_sessions,
            total_duration=round(total_duration, 2),
            chart_data=list(buckets.values()),
        ),
    )


def get_tracking_by_week(auth_id: int, target_date: date) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id
    # Range: Start of week (Monday) to End of week (Sunday) containing target_date
    start_of_week = target_date - timedelta(days=target_date.weekday())
    end_of_week = start_of_week + timedelta(days=6)

    start_dt = datetime.combine(start_of_week, time.min)
    end_dt = datetime.combine(end_of_week, time.max)

    sessions = session_repository.get_sessions_by_time_range(user_id, start_dt, end_dt)

    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    buckets = {
        i: TrackingPoint(label=day, count=0, total_duration=0.0)
        for i, day in enumerate(days)
    }

    total_sessions = 0
    total_duration = 0.0

    for session in sessions:
        if not session.start_time:
            continue

        weekday = session.start_time.weekday()  # 0 = Mon, 6 = Sun
        duration = _calculate_duration(session)

        buckets[weekday].count += 1
        buckets[weekday].total_duration += duration

        total_sessions += 1
        total_duration += duration

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=TrackingResponse(
            total_sessions=total_sessions,
            total_duration=round(total_duration, 2),
            chart_data=list(buckets.values()),
        ),
    )


def get_tracking_by_month(auth_id: int, month: int, year: int) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id
    # Range: 1st of month to last day of month
    _, day_count = calendar.monthrange(year, month)

    start_of_month = datetime(year, month, 1, 0, 0, 0)
    end_of_month = datetime(year, month, day_count, 23, 59, 59, 999999)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_of_month, end_of_month
    )

    buckets = {
        d: TrackingPoint(label=f"{d:02}/{month:02}", count=0, total_duration=0.0)
        for d in range(1, day_count + 1)
    }

    total_sessions = 0
    total_duration = 0.0

    for session in sessions:
        if not session.start_time:
            continue

        day = session.start_time.day
        duration = _calculate_duration(session)

        buckets[day].count += 1
        buckets[day].total_duration += duration

        total_sessions += 1
        total_duration += duration

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=TrackingResponse(
            total_sessions=total_sessions,
            total_duration=round(total_duration, 2),
            chart_data=list(buckets.values()),
        ),
    )


def get_tracking_by_year(auth_id: int, year: int) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id
    # Range: Jan 1st to Dec 31st
    start_of_year = datetime(year, 1, 1, 0, 0, 0)
    end_of_year = datetime(year, 12, 31, 23, 59, 59, 999999)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_of_year, end_of_year
    )

    months = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    ]
    buckets = {
        m: TrackingPoint(label=month, count=0, total_duration=0.0)
        for m, month in enumerate(months, start=1)
    }

    total_sessions = 0
    total_duration = 0.0

    for session in sessions:
        if not session.start_time:
            continue

        month = session.start_time.month
        duration = _calculate_duration(session)

        buckets[month].count += 1
        buckets[month].total_duration += duration

        total_sessions += 1
        total_duration += duration

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=TrackingResponse(
            total_sessions=total_sessions,
            total_duration=round(total_duration, 2),
            chart_data=list(buckets.values()),
        ),
    )


def get_monthly_streaks(auth_id: int, month: int, year: int) -> StreakResponse:
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            raise HTTPException(status_code=404, detail="User not found")

def get_tracking_by_day(auth_id: int, target_date: date) -> TrackingResponse:
    user_id = _get_user_id(auth_id)

    # Range: Target date 00:00 to 23:59
    start_of_day = datetime.combine(target_date, time.min)
    end_of_day = datetime.combine(target_date, time.max)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_of_day, end_of_day
    )

    # Initialize buckets for 24 hours
    buckets: Dict[int, TrackingPoint] = {
        h: TrackingPoint(label=f"{h:02}:00", count=0, total_duration=0.0)
        for h in range(24)
    }

    total_sessions = 0
    total_duration = 0.0

    for session in sessions:
        if not session.start_time:
            continue
        # Define time range for the given month and year
        start_time = datetime(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end_time = datetime(year, month, last_day, 23, 59, 59)

        # Get sessions in range
        sessions = session_repository.get_sessions_by_time_range(
            user_id, start_time, end_time
        )

        # Count unique days
        unique_days = set()
        for session in sessions:
            if session.start_time:
                unique_days.add(session.start_time.strftime("%Y-%m-%d"))

        return StreakResponse(month=month, year=year, streak_count=len(unique_days))

    return TrackingResponse(
        total_sessions=total_sessions,
        total_duration=round(total_duration, 2),
        chart_data=list(buckets.values()),
    )


def get_tracking_by_week(auth_id: int, target_date: date) -> TrackingResponse:
    user_id = _get_user_id(auth_id)
    # Range: Start of week (Monday) to End of week (Sunday) containing target_date
    start_of_week = target_date - timedelta(days=target_date.weekday())
    end_of_week = start_of_week + timedelta(days=6)

    start_dt = datetime.combine(start_of_week, time.min)
    end_dt = datetime.combine(end_of_week, time.max)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


def get_completed_tasks_count(auth_id: int, target_date: date) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id

    start_of_day = datetime.combine(target_date, time.min)
    end_of_day = datetime.combine(target_date, time.max)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_of_day, end_of_day
    )

    total_tasks = 0
    for session in sessions:
        tasks = session.completed_tasks or []
        total_tasks += len(tasks)

    return TrackingResponse(
        total_sessions=total_sessions,
        total_duration=round(total_duration, 2),
        chart_data=list(buckets.values()),
    )


def get_tracking_by_month(auth_id: int, month: int, year: int) -> TrackingResponse:
    user_id = _get_user_id(auth_id)
    # Range: 1st of month to last day of month
    _, day_count = calendar.monthrange(year, month)
    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=CountTaskResponse(count=total_tasks),
    )


def get_total_duration(auth_id: int, target_date: date) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id

    start_of_day = datetime.combine(target_date, time.min)
    end_of_day = datetime.combine(target_date, time.max)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_of_day, end_of_day
    )

    total_duration = 0.0
    for session in sessions:
        if session.start_time:
            total_duration += _calculate_duration(session)

    return TrackingResponse(
        total_sessions=total_sessions,
        total_duration=round(total_duration, 2),
        chart_data=list(buckets.values()),
    )


def get_tracking_by_year(auth_id: int, year: int) -> TrackingResponse:
    user_id = _get_user_id(auth_id)
    # Range: Jan 1st to Dec 31st
    start_of_year = datetime(year, 1, 1, 0, 0, 0)
    end_of_year = datetime(year, 12, 31, 23, 59, 59, 999999)
    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=DurationSessionResponse(total_duration=round(total_duration, 2)),
    )


def get_sessions_list_by_date(auth_id: int, target_date: date) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id

    start_of_day = datetime.combine(target_date, time.min)
    end_of_day = datetime.combine(target_date, time.max)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_of_day, end_of_day
    )

    session_list = []
    for session in sessions:
        if not session.start_time:
            continue
        
        duration = _calculate_duration(session)
        tasks = session.completed_tasks or []
        
        scenario_name = session.scenario.title if session.scenario else "Unknown"
        scenario_tasks = session.scenario.expected_result if session.scenario and session.scenario.expected_result else []
        
        session_list.append(
            SessionSimpleStatsResponse(
                id=session.id,
                start_time=session.start_time,
                duration=duration,
                completed_tasks_count=len(tasks),
                scenario_name=scenario_name,
                total_tasks_count=len(scenario_tasks),
            )
        )

    return TrackingResponse(
        total_sessions=total_sessions,
        total_duration=round(total_duration, 2),
        chart_data=list(buckets.values()),
    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=DailySessionListResponse(sessions=session_list),
    )
