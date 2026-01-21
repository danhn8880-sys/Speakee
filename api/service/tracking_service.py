import calendar
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List

from fastapi import HTTPException
from loguru import logger

from api.schema.api_response_schema import MessageResponse
from api.schema.diary_schema import StreakResponse
from api.schema.session_schema import (
    WeeklyTaskCountResponse,
    DailyTaskCount,
    WeeklyScoreResponse,
    WeeklyScoreResponse,
    DailyScore,
    DailyTaskStat,
    MonthlySummaryResponse,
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

def _get_week_time_range(target_date: date):
    start_of_week = target_date - timedelta(days=target_date.weekday())
    end_of_week = start_of_week + timedelta(days=6)
    start_dt = datetime.combine(start_of_week, time.min)
    end_dt = datetime.combine(end_of_week, time.max)
    return start_dt, end_dt, start_of_week, end_of_week


def get_weekly_task_counts(auth_id: int, target_date: date) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id

    start_dt, end_dt, start_of_week, end_of_week = _get_week_time_range(target_date)

    sessions = session_repository.get_sessions_by_time_range(
        user_id, start_dt, end_dt
    )

    # Init buckets for 7 days
    daily_map = {}
    for i in range(7):
        current_date = start_of_week + timedelta(days=i)
        daily_map[current_date] = DailyTaskCount(
            date=current_date,
            day_name=current_date.strftime("%a"),
            task_count=0
        )

    for session in sessions:
        if not session.start_time:
            continue
        session_date = session.start_time.date()
        if session_date in daily_map:
            tasks = session.completed_tasks or []
            daily_map[session_date].task_count += len(tasks)

    daily_counts = sorted(daily_map.values(), key=lambda x: x.date)
    total_week = sum(d.task_count for d in daily_counts)

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=WeeklyTaskCountResponse(
            week_start=start_of_week,
            week_end=end_of_week,
            daily_counts=daily_counts,
            total_tasks_week=total_week,
        ),
    )



def _init_daily_score_map(start_of_week: date) -> Dict:
    daily_map = {}
    for i in range(7):
        cur_date = start_of_week + timedelta(days=i)
        daily_map[cur_date] = {
            "fluency": 0.0,
            "vocabulary": 0.0,
            "pronunciation": 0.0,
            "accuracy": 0.0,
            "development": 0.0,
            "count": 0,  # Number of sentences with scores
        }
    return daily_map


def _get_sentence_feedback_score(feedback: Any) -> float:
    if not feedback:
        return 0.0
    if isinstance(feedback, dict):
        return float(feedback.get("score", 0.0))
    if hasattr(feedback, "score"):
        return float(feedback.score)
    return 0.0


def _aggregate_scores_from_sessions(sessions: List, daily_map: Dict):
    for session in sessions:
        if not session.start_time:
            continue

        d = session.start_time.date()
        if d not in daily_map:
            continue

        bucket = daily_map[d]

        for sent in session.sentences:
            feedbacks = [
                sent.pronunciation_feedback,
                sent.fluency_feedback,
                sent.vocabulary_feedback,
                sent.accuracy_feedback,
                sent.development_feedback,
            ]
            
            # If any feedback is present, we count this sentence and sum up scores
            if any(feedbacks):
                bucket["fluency"] += _get_sentence_feedback_score(sent.fluency_feedback)
                bucket["vocabulary"] += _get_sentence_feedback_score(
                    sent.vocabulary_feedback
                )
                bucket["pronunciation"] += _get_sentence_feedback_score(
                    sent.pronunciation_feedback
                )
                bucket["accuracy"] += _get_sentence_feedback_score(
                    sent.accuracy_feedback
                )
                bucket["development"] += _get_sentence_feedback_score(
                    sent.development_feedback
                )
                bucket["count"] += 1


def _build_weekly_response_data(daily_map: Dict, start_of_week: date, sessions: List):
    daily_scores = []
    total_week_overall = 0.0
    days_with_data = 0

    for i in range(7):
        cur_date = start_of_week + timedelta(days=i)
        bucket = daily_map[cur_date]
        count = bucket["count"]

        ds = DailyScore(
            date=cur_date,
            day_name=cur_date.strftime("%a"),
        )

        # Calculate session count for the day
        daily_session_count = sum(
            1 for s in sessions if s.start_time and s.start_time.date() == cur_date
        )
        ds.session_count = daily_session_count

        if count > 0:
            ds.fluency = round(bucket["fluency"] / count, 2)
            ds.vocabulary = round(bucket["vocabulary"] / count, 2)
            ds.pronunciation = round(bucket["pronunciation"] / count, 2)
            ds.accuracy = round(bucket["accuracy"] / count, 2)
            ds.development = round(bucket["development"] / count, 2)

            ds.overall = round(
                (
                    ds.fluency
                    + ds.vocabulary
                    + ds.pronunciation
                    + ds.accuracy
                    + ds.development
                )
                / 5,
                2,
            )

            total_week_overall += ds.overall
            days_with_data += 1

        daily_scores.append(ds)

    avg_week = 0.0
    if days_with_data > 0:
        avg_week = round(total_week_overall / days_with_data, 2)

    return daily_scores, avg_week


def get_weekly_scores(auth_id: int, target_date: date) -> MessageResponse:
    user_id = _get_user_id(auth_id)
    if not user_id:
        return user_id

    start_dt, end_dt, start_of_week, end_of_week = _get_week_time_range(target_date)

    sessions = session_repository.get_sessions_by_time_range(user_id, start_dt, end_dt)

    daily_map = _init_daily_score_map(start_of_week)
    _aggregate_scores_from_sessions(sessions, daily_map)

    daily_scores, avg_week = _build_weekly_response_data(
        daily_map, start_of_week, sessions
    )

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=WeeklyScoreResponse(
            week_start=start_of_week,
            week_end=end_of_week,
            daily_scores=daily_scores,
            average_overall_week=avg_week,
        ),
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
