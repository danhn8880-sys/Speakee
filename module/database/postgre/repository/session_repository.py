
from fastapi_sqlalchemy import db
from sqlalchemy import DateTime, desc, or_
from datetime import datetime, timedelta, date
from ..tables import Session, Scenario
from typing import Optional

def create_session(data: Session):
    try:
        db.session.add(data)
        db.session.commit()
        db.session.refresh(data)
        return data
    except Exception as e:
        db.session.rollback()
        raise


def get_all_sessions(user_id: int, skip: int = 0, limit: int = 10, _date: Optional[date] = None):
    """Lấy danh sách session của user có phân trang"""
    query = db.session.query(Session).filter(Session.user_id == user_id)

    if _date:
        from sqlalchemy import cast, Date
        query = query.filter(cast(Session.start_time, Date) == _date)

    sessions = (
        query.order_by(desc(Session.end_time), desc(Session.id))
        .offset(skip)
        .limit(limit)
        .all()
    )
    
    return sessions


def get_session(session_id: int, user_id: int):
    return (
        db.session.query(Session)
        .filter((Session.id == session_id) & (Session.user_id == user_id))
        .first()
    )



def get_sessions_by_scenario_id(
    scenario_id: int, user_id: int, skip: int = 0, limit: int = 10
):
    """Lấy danh sách các lần luyện tập của một kịch bản cụ thể"""
    return (
        db.session.query(Session)
        .filter(Session.scenario_id == scenario_id, Session.user_id == user_id)
        .order_by(desc(Session.id))
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_sessions_by_scenario_type_id(
    type_id: int, user_id: int, skip: int = 0, limit: int = 10
):
    """Lấy danh sách session theo loại kịch bản"""
    return (
        db.session.query(Session)
        .join(Scenario, Session.scenario_id == Scenario.id)
        .filter(Scenario.type_id == type_id, Session.user_id == user_id)
        .order_by(desc(Session.id))
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_done_scenario_ids(user_id: int, scenario_ids: list[int]) -> set[int]:
    """Lấy danh sách ID các kịch bản đã làm bởi user (đã có session)"""
    if not scenario_ids:
        return set()
    results = db.session.query(Session.scenario_id).filter(
        Session.user_id == user_id,
        Session.scenario_id.in_(scenario_ids)
    ).distinct().all()
    return {r[0] for r in results}


def get_session_by_sentence(id: int):
    return db.session.query(Session).filter(Session.id == id).one_or_none()


def get_recent_active_session(user_id: int, scenario_id: int):
    """Get the most recent session for a user and scenario (by end_time, excluding old sessions without end_time)"""
    return (
        db.session.query(Session)
        .filter(
            Session.user_id == user_id,
            Session.scenario_id == scenario_id,
            Session.end_time != None,
        )
        .order_by(desc(Session.end_time))
        .first()
    )


def is_session_resumable(session: Session, timeout_minutes: int = 1) -> bool:
    """Check if session is resumable (end_time within timeout)"""
    if not session or not session.end_time:
        return False
    threshold = datetime.now() - timedelta(minutes=timeout_minutes)
    return session.end_time >= threshold


def update_end_time(session_id: int):
    """Update end_time timestamp for a session (called on each user interaction)"""
    try:
        result = (
            db.session.query(Session)
            .filter(Session.id == session_id)
            .update({Session.end_time: datetime.now()})
        )
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise


def update_session_end_time(id: int, end_time):
    try:
        result = (
            db.session.query(Session)
            .filter(Session.id == id)
            .update({Session.end_time: end_time.end_time})
        )
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise


def delete_session(id: int):
    try:
        result = db.session.query(Session).filter(Session.id == id).delete()
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise


def get_sessions_by_time_range(user_id: int, start_time: datetime, end_time: datetime):
    """Get sessions for a user within a specific time range"""
    return (
        db.session.query(Session)
        .filter(
            Session.user_id == user_id,
            Session.start_time >= start_time,
            Session.start_time <= end_time,
        )
        .all()
    )


def get_user_session_dates(user_id: int):
    """Lấy tất cả start_time của session của user để tính streak"""
    results = (
        db.session.query(Session.start_time).filter(Session.user_id == user_id).all()
    )
    return [r[0] for r in results if r[0]]


def add_completed_tasks(session_id: int, new_tasks: list[str]) -> bool:
    """
    Thêm các task mới vào danh sách completed_tasks của session.
    Merge với existing tasks để tránh duplicate.

    Args:
        session_id: ID của session
        new_tasks: Danh sách các task mới cần thêm

    Returns:
        True nếu update thành công, False nếu thất bại
    """
    if not new_tasks:
        return True

    try:
        session = db.session.query(Session).filter(Session.id == session_id).first()
        if not session:
            return False

        # Merge existing tasks với new tasks
        existing_tasks = session.completed_tasks or []
        updated_tasks = list(set(existing_tasks + new_tasks))

        result = (
            db.session.query(Session)
            .filter(Session.id == session_id)
            .update({Session.completed_tasks: updated_tasks})
        )
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise


def get_completed_tasks(session_id: int) -> list[str]:
    """Lấy danh sách completed_tasks của session"""
    session = db.session.query(Session).filter(Session.id == session_id).first()
    return session.completed_tasks if session and session.completed_tasks else []
