import calendar
from datetime import date, datetime, time, timedelta
from typing import Dict, List

from fastapi import HTTPException
from loguru import logger

from api.schema.api_response_schema import MessageResponse
from api.schema.diary_schema import StreakResponse
from api.schema.session_schema import (
    CountTaskResponse,
    DurationSessionResponse,
    DailySessionListResponse,
    SessionSimpleStatsResponse,
)
from module.database.postgre.repository import (
    session_repository,
    user_repository,
)


def _get_user_id(auth_id: int) -> int:
    user_id = user_repository.get_user_id_by_auth_id(auth_id)
    if not user_id:
        return MessageResponse(
            status_code=404, is_successful=False, data="User not found"
        )
    return user_id


def _calculate_duration(session) -> float:
    """Calculate session duration in minutes"""
    if not session.end_time or not session.start_time:
        return 0.0

    delta = session.end_time - session.start_time
    minutes = delta.total_seconds() / 60
    return round(max(0, minutes), 2)

def get_monthly_streaks(auth_id: int, month: int, year: int) -> StreakResponse:
    try:
        user_id = user_repository.get_user_id_by_auth_id(auth_id)
        if not user_id:
            raise HTTPException(status_code=404, detail="User not found")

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

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=DailySessionListResponse(sessions=session_list),
    )
