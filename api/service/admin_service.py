from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi_sqlalchemy import db
from loguru import logger
from sqlalchemy import desc
from sqlalchemy.orm import joinedload, subqueryload

from module.database.postgre.tables import Session, User


def get_admin_dashboard_data(skip: int = 0, limit: int = 20) -> Dict[str, Any]:
    """
    Get aggregated data for all users for the admin dashboard with optimization.
    """
    logger.info(f"Get admin dashboard data (skip={skip}, limit={limit})")

    # Get total count for pagination
    total_count = db.session.query(User).count()

    # Use eager loading to avoid N+1 queries
    users = (
        db.session.query(User)
        .options(
            joinedload(User.auth),
            subqueryload(User.sessions).subqueryload(Session.sentences),
        )
        .order_by(desc(User.created_at))
        .offset(skip)
        .limit(limit)
        .all()
    )

    dashboard_data = []

    for user in users:
        stats = _calculate_user_stats(user)
        dashboard_data.append(stats)

    return {"users": dashboard_data, "total": total_count, "skip": skip, "limit": limit}


def _calculate_user_stats(user: User) -> Dict[str, Any]:
    """
    Calculate stats for a single user.
    """
    # Initialize stats
    total_duration_minutes = 0.0
    unique_scenarios = set()
    total_score = 0.0
    score_count = 0

    # Use already loaded sessions (eagerly loaded in parent)
    sessions = user.sessions

    # Track ALL active days (no time restriction)
    last_30_days = datetime.now() - timedelta(days=30)
    all_active_days = set()  # All days with a session ever
    active_days_last_30 = set()  # Days with a session in the last 30 days

    for session in sessions:
        # 2. Thời gian sử dụng
        if session.start_time and session.end_time:
            duration = (session.end_time - session.start_time).total_seconds() / 60
            total_duration_minutes += max(0, duration)

        # 3. Số kịch bản đã dùng
        if session.scenario_id:
            unique_scenarios.add(session.scenario_id)

        # Tracking progress — collect ALL days (no 30-day filter)
        if session.start_time:
            all_active_days.add(session.start_time.date())
            if session.start_time >= last_30_days:
                active_days_last_30.add(session.start_time.date())

        # 4. Overall feedbacks và điểm
        for sentence in session.sentences:
            feedbacks = [
                sentence.pronunciation_feedback,
                sentence.fluency_feedback,
                sentence.vocabulary_feedback,
                sentence.accuracy_feedback,
                sentence.development_feedback,
            ]

            sent_scores = []
            for fb in feedbacks:
                if fb:
                    score = _get_score(fb)
                    sent_scores.append(score)

            if sent_scores:
                avg_sent = sum(sent_scores) / len(sent_scores)
                total_score += avg_sent
                score_count += 1

    # 5. Tracking tiến độ (bảng/calendar)
    # We provide the list of unique active days for the template to render

    # 6. Survey info
    # Taken from User table fields:fullname, job, age, level, goal

    return {
        "user_id": user.id,
        "email": user.auth.email if user.auth else "N/A",
        "fullname": user.fullname or "Unknown",
        "created_at": user.created_at,
        "total_duration_minutes": round(total_duration_minutes, 1),
        "scenario_count": len(unique_scenarios),
        "average_score": round(total_score / score_count, 1) if score_count > 0 else 0,
        # active_days_30_days: kept for "Active (Last 30d)" summary card in dashboard
        "active_days_30_days": len(active_days_last_30),
        # active_days_list: ALL days (ever) the user had a session — no time restriction
        "active_days_list": sorted(list(all_active_days), reverse=True),
        "survey_info": {
            "job": user.job,
            "age": user.age,
            "level": user.level,
            "goal": user.goal,
        },
    }


def _get_score(feedback: Any) -> float:
    if not feedback:
        return 0.0
    
    score = 0.0
    if isinstance(feedback, dict):
        score = float(feedback.get("score", 0.0))
    elif hasattr(feedback, "score"):
        score = float(feedback.score)
    
    # Normalize: if score is > 10 (e.g. 100), scale it down to 10
    if score > 10:
        score = score / 10
        
    return score


def get_detailed_users_list(skip: int = 0, limit: int = 20) -> Dict[str, Any]:
    """
    Get all users with all raw table fields for the specialized user dashboard.
    """
    logger.info(f"Get detailed users list (skip={skip}, limit={limit})")

    total_count = db.session.query(User).count()

    users = (
        db.session.query(User)
        .options(joinedload(User.auth))
        .order_by(desc(User.created_at))
        .offset(skip)
        .limit(limit)
        .all()
    )

    user_list = []
    for user in users:
        user_list.append(
            {
                "id": user.id,
                "email": user.auth.email if user.auth else "N/A",
                "fullname": user.fullname,
                "job": user.job,
                "age": user.age,
                "level": user.level,
                "goal": user.goal,
                "created_at": user.created_at,
                "updated_at": user.updated_at,
            }
        )

    return {"users": user_list, "total": total_count, "skip": skip, "limit": limit}


def get_latest_sessions(skip: int = 0, limit: int = 20) -> Dict[str, Any]:
    """
    Get the latest learning sessions for the admin dashboard.
    """
    logger.info(f"Get latest sessions (skip={skip}, limit={limit})")

    total_count = db.session.query(Session).count()

    sessions = (
        db.session.query(Session)
        .options(joinedload(Session.user), joinedload(Session.scenario))
        .order_by(desc(Session.created_at))
        .offset(skip)
        .limit(limit)
        .all()
    )

    session_list = []
    for session in sessions:
        duration_minutes = 0.0
        if session.start_time and session.end_time:
            duration_minutes = (
                session.end_time - session.start_time
            ).total_seconds() / 60

        session_list.append(
            {
                "id": session.id,
                "user_id": session.user_id,
                "user_name": session.user.fullname if session.user else "N/A",
                "scenario_title": session.scenario.title if session.scenario else "N/A",
                "start_time": session.start_time,
                "end_time": session.end_time,
                "duration_minutes": round(duration_minutes, 1),
                "tasks_count": (
                    len(session.completed_tasks) if session.completed_tasks else 0
                ),
                "created_at": session.created_at,
            }
        )

    return {
        "sessions": session_list,
        "total": total_count,
        "skip": skip,
        "limit": limit,
    }


def get_session_by_id(session_id: int) -> Optional[Dict[str, Any]]:
    """
    Get all details of a single session.
    """
    logger.info(f"Get session detail for ID={session_id}")

    session = (
        db.session.query(Session)
        .options(
            joinedload(Session.user).joinedload(User.auth),
            joinedload(Session.scenario),
            subqueryload(Session.sentences),
        )
        .filter(Session.id == session_id)
        .first()
    )

    if not session:
        return None

    duration_minutes = 0.0
    if session.start_time and session.end_time:
        duration_minutes = (session.end_time - session.start_time).total_seconds() / 60

    return {
        "id": session.id,
        "user": {
            "id": session.user_id,
            "fullname": session.user.fullname if session.user else "N/A",
            "email": (
                session.user.auth.email if session.user and session.user.auth else "N/A"
            ),
            "job": session.user.job if session.user else "N/A",
            "level": session.user.level if session.user else "N/A",
        },
        "scenario": {
            "id": session.scenario_id,
            "title": session.scenario.title if session.scenario else "N/A",
            "ai_role": session.scenario.ai_role if session.scenario else "N/A",
            "user_role": session.scenario.user_role if session.scenario else "N/A",
            "description": (
                session.scenario.extra_description if session.scenario else "N/A"
            ),
        },
        "start_time": session.start_time,
        "end_time": session.end_time,
        "duration_minutes": round(duration_minutes, 1),
        "completed_tasks": session.completed_tasks or [],
        "created_at": session.created_at,
        "sentences": [
            {
                "id": sent.id,
                "ai_content": sent.ai_content,
                "user_content": sent.user_content,
                "feedbacks": {
                    "pronunciation": _format_session_feedback(sent.pronunciation_feedback, "pronunciation"),
                    "fluency": _format_session_feedback(sent.fluency_feedback, "fluency"),
                    "accuracy": _format_session_feedback(sent.accuracy_feedback, "accuracy"),
                    "vocabulary": _format_session_feedback(sent.vocabulary_feedback, "vocabulary"),
                    "development": _format_session_feedback(sent.development_feedback, "development"),
                },
                "avg_score": _calculate_avg_sent_score(sent),
            }
            for sent in session.sentences
        ],
    }


def _format_session_feedback(fb: Any, fb_type: str) -> Optional[Dict[str, Any]]:
    if not fb:
        return None

    score = 0.0
    text = ""
    suggestion = ""

    # Check if fb is a dict or an object
    def get_val(key, default=""):
        if isinstance(fb, dict):
            return fb.get(key, default)
        return getattr(fb, key, default)

    score = _get_score(fb)
    
    if fb_type == "pronunciation":
        text = get_val("message", "")
    elif fb_type == "vocabulary":
        text = get_val("assessment", "")
    elif fb_type == "accuracy":
        num_errors = get_val("num_grammar_errors", 0)
        text = f"Grammar errors: {num_errors}"
        errors = get_val("grammar_errors", [])
        if errors and len(errors) > 0:
            err = errors[0]
            if isinstance(err, dict):
                expl = err.get("explanation", [])
                suggestion = expl[0] if expl else ""
            else:
                suggestion = err.explanation[0] if err.explanation else ""
    elif fb_type == "development":
        suggs = get_val("suggestions", [])
        text = " ".join(suggs) if isinstance(suggs, list) else suggs
    elif fb_type == "fluency":
        text = f"Pause ratio: {get_val('pause_ratio', 0)}, Pauses: {get_val('num_pauses', 0)}"

    return {
        "score": round(score, 2),
        "text": text,
        "suggestion": suggestion,
    }


def _calculate_avg_sent_score(sentence: Any) -> float:
    feedbacks = [
        sentence.pronunciation_feedback,
        sentence.fluency_feedback,
        sentence.vocabulary_feedback,
        sentence.accuracy_feedback,
        sentence.development_feedback,
    ]
    
    scores = []
    # Pronunciation
    if sentence.pronunciation_feedback:
        scores.append(_get_score(sentence.pronunciation_feedback))
    # Fluency
    if sentence.fluency_feedback:
        scores.append(_get_score(sentence.fluency_feedback))
    # Vocabulary
    if sentence.vocabulary_feedback:
        scores.append(_get_score(sentence.vocabulary_feedback))
    # Accuracy
    if sentence.accuracy_feedback:
        scores.append(_get_score(sentence.accuracy_feedback))
    # Development
    if sentence.development_feedback:
        dev_score = _get_score(sentence.development_feedback)
        scores.append(dev_score)
        
    return round(sum(scores) / len(scores), 1) if scores else 0.0
