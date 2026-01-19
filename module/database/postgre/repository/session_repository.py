
from fastapi_sqlalchemy import db
from sqlalchemy import DateTime, desc
from datetime import datetime, timedelta
from ..tables import Session, Scenario


def create_session(data: Session):
    try:
        db.session.add(data)
        db.session.commit()
        db.session.refresh(data)
        return data
    except Exception as e:
        db.session.rollback()
        raise


def get_all_sessions(user_id: int, skip: int = 0, limit: int = 10):
    """Lấy danh sách session của user có phân trang"""
    return (
        db.session.query(Session)
        .filter(Session.user_id == user_id)
        .order_by(desc(Session.last_active), desc(Session.id))
        .offset(skip)
        .limit(limit)
        .all()
    )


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


def get_session_by_sentence(id: int):
    return db.session.query(Session).filter(Session.id == id).one_or_none()


def get_last_active_session(user_id: int):
    """Get the most recent active session for a user (not ended)"""
    return (
        db.session.query(Session)
        .filter(
            Session.user_id == user_id, Session.end_time == None  # Session not ended
        )
        .order_by(desc(Session.last_active))
        .first()
    )


def is_session_resumable(session: Session, timeout_minutes: int = 1) -> bool:
    """Check if session is resumable (last_active within timeout)"""
    if not session or not session.last_active:
        return False
    threshold = datetime.now() - timedelta(minutes=timeout_minutes)
    return session.last_active >= threshold


def update_last_active(session_id: int):
    """Update last_active timestamp for a session"""
    try:
        result = (
            db.session.query(Session)
            .filter(Session.id == session_id)
            .update({Session.last_active: datetime.now()})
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
