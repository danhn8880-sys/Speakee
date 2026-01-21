import calendar
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List

from fastapi import HTTPException
from loguru import logger

from api.schema.api_response_schema import MessageResponse
from api.schema.diary_schema import StreakResponse
from api.schema.session_schema import (
    WeeklySummaryResponse,
    DailyWeeklyStats,
    DailyTaskStat,
    MonthlySummaryResponse,
    DailySummaryResponse,
    SessionSimpleStatsResponse,
)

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


def get_daily_summary(auth_id: int, target_date: date) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id

    start_of_day = datetime.combine(target_date, time.min)
    end_of_day = datetime.combine(target_date, time.max)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_of_day, end_of_day
    )

    total_tasks_count = 0
    total_duration = 0.0
    session_list = []

    for session in sessions:
        if not session.start_time:
            continue
        
        duration = _calculate_duration(session)
        total_duration += duration
        
        tasks = session.completed_tasks or []
        total_tasks_count += len(tasks)
        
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
        data=DailySummaryResponse(
            date=target_date,
            total_tasks_count=total_tasks_count,
            total_duration_minutes=round(total_duration, 2),
            sessions=session_list,
        ),
    )

def _get_week_time_range(target_date: date):
    start_of_week = target_date - timedelta(days=target_date.weekday())
    end_of_week = start_of_week + timedelta(days=6)
    start_dt = datetime.combine(start_of_week, time.min)
    end_dt = datetime.combine(end_of_week, time.max)
    return start_dt, end_dt, start_of_week, end_of_week


def _init_weekly_stats_map(start_of_week: date) -> Dict:
    daily_map = {}
    for i in range(7):
        current_date = start_of_week + timedelta(days=i)
        daily_map[current_date] = {
            "day_name": current_date.strftime("%a"),
            "task_count": 0,
            "fluency": 0.0,
            "vocabulary": 0.0,
            "pronunciation": 0.0,
            "accuracy": 0.0,
            "development": 0.0,
            "count": 0,  # Number of sentences with scores
        }
    return daily_map


def _aggregate_weekly_data(sessions: List, daily_map: Dict):
    for session in sessions:
        if not session.start_time:
            continue
        
        d = session.start_time.date()
        if d in daily_map:
            bucket = daily_map[d]
            
            # Tasks
            tasks = session.completed_tasks or []
            bucket["task_count"] += len(tasks)

            # Scores
            for sent in session.sentences:
                feedbacks = [
                    sent.pronunciation_feedback,
                    sent.fluency_feedback,
                    sent.vocabulary_feedback,
                    sent.accuracy_feedback,
                    sent.development_feedback,
                ]
                if any(feedbacks):
                    bucket["fluency"] += _get_sentence_feedback_score(sent.fluency_feedback)
                    bucket["vocabulary"] += _get_sentence_feedback_score(sent.vocabulary_feedback)
                    bucket["pronunciation"] += _get_sentence_feedback_score(sent.pronunciation_feedback)
                    bucket["accuracy"] += _get_sentence_feedback_score(sent.accuracy_feedback)
                    bucket["development"] += _get_sentence_feedback_score(sent.development_feedback)
                    bucket["count"] += 1


def _build_weekly_response(daily_map: Dict, start_of_week: date, end_of_week: date, sessions: List):
    daily_stats = []
    total_tasks_week = 0
    total_week_overall_score = 0.0
    days_with_score = 0

    dates = sorted(daily_map.keys())
    for d in dates:
        bucket = daily_map[d]
        count = bucket["count"]
        
        stat = DailyWeeklyStats(
            date=d,
            day_name=bucket["day_name"],
            task_count=bucket["task_count"]
        )
        total_tasks_week += bucket["task_count"]
        
        # Calculate session count
        stat.session_count = sum(1 for s in sessions if s.start_time and s.start_time.date() == d)

        if count > 0:
            stat.fluency = round(bucket["fluency"] / count, 2)
            stat.vocabulary = round(bucket["vocabulary"] / count, 2)
            stat.pronunciation = round(bucket["pronunciation"] / count, 2)
            stat.accuracy = round(bucket["accuracy"] / count, 2)
            stat.development = round(bucket["development"] / count, 2)
            stat.overall = round(
                (stat.fluency + stat.vocabulary + stat.pronunciation + stat.accuracy + stat.development) / 5, 2
            )
            total_week_overall_score += stat.overall
            days_with_score += 1

        daily_stats.append(stat)

    avg_overall_week = 0.0
    if days_with_score > 0:
        avg_overall_week = round(total_week_overall_score / days_with_score, 2)

    return WeeklySummaryResponse(
        week_start=start_of_week,
        week_end=end_of_week,
        daily_stats=daily_stats,
        total_tasks_week=total_tasks_week,
        average_overall_week=avg_overall_week,
    )


def _get_month_time_range(month: int, year: int):
    _, day_count = calendar.monthrange(year, month)
    start_of_month = datetime(year, month, 1, 0, 0, 0)
    end_of_month = datetime(year, month, day_count, 23, 59, 59, 999999)
    return start_of_month, end_of_month, day_count


def _init_monthly_stats_map(month: int, year: int, day_count: int) -> Dict:
    daily_stats_map = {}
    for d in range(1, day_count + 1):
        current_date = date(year, month, d)
        daily_stats_map[current_date] = {
            "task_count": 0,
        }
    return daily_stats_map


def _aggregate_monthly_data(sessions: List, daily_stats_map: Dict):
    total_duration_minutes = 0.0
    total_score = 0.0
    score_count = 0

    for session in sessions:
        if not session.start_time:
            continue

        # Duration
        total_duration_minutes += _calculate_duration(session)

        # Tasks
        d = session.start_time.date()
        if d in daily_stats_map:
            tasks = session.completed_tasks or []
            daily_stats_map[d]["task_count"] += len(tasks)

        # Scores
        for sent in session.sentences:
            feedbacks = [
                sent.pronunciation_feedback,
                sent.fluency_feedback,
                sent.vocabulary_feedback,
                sent.accuracy_feedback,
                sent.development_feedback,
            ]
            if any(feedbacks):
                sent_scores = []
                for fb in feedbacks:
                    if fb:
                        sent_scores.append(_get_sentence_feedback_score(fb))
                
                if sent_scores:
                    avg_sent = sum(sent_scores) / len(sent_scores)
                    total_score += avg_sent
                    score_count += 1
    
    return total_duration_minutes, total_score, score_count


def _build_monthly_response(daily_stats_map: Dict, total_duration_minutes: float, total_score: float, score_count: int):
    daily_stats_list = []
    dates = sorted(daily_stats_map.keys())
    for d in dates:
        daily_stats_list.append(
            DailyTaskStat(
                date=d,
                completed_tasks_count=daily_stats_map[d]["task_count"]
            )
        )

    avg_monthly_score = 0.0
    if score_count > 0:
        avg_monthly_score = round(total_score / score_count, 2)

    total_duration_hours = round(total_duration_minutes / 60, 2)

    return MonthlySummaryResponse(
        daily_stats=daily_stats_list,
        total_duration_hours=total_duration_hours,
        average_monthly_score=avg_monthly_score,
    )


def get_monthly_summary(auth_id: int, month: int, year: int) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id

    start_of_month, end_of_month, day_count = _get_month_time_range(month, year)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_of_month, end_of_month
    )

    daily_stats_map = _init_monthly_stats_map(month, year, day_count)
    
    total_dur, total_score, score_cnt = _aggregate_monthly_data(sessions, daily_stats_map)
    
    data = _build_monthly_response(daily_stats_map, total_dur, total_score, score_cnt)

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=data,
    )


def _get_sentence_feedback_score(feedback: Any) -> float:
    if not feedback:
        return 0.0
    if isinstance(feedback, dict):
        return float(feedback.get("score", 0.0))
    if hasattr(feedback, "score"):
        return float(feedback.score)
    return 0.0


def get_weekly_summary(auth_id: int, target_date: date) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id

    start_dt, end_dt, start_of_week, end_of_week = _get_week_time_range(target_date)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_dt, end_dt
    )

    daily_map = _init_weekly_stats_map(start_of_week)
    _aggregate_weekly_data(sessions, daily_map)
    data = _build_weekly_response(daily_map, start_of_week, end_of_week, sessions)

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=data,
    )
