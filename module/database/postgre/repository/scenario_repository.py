from fastapi_sqlalchemy import db
from ..tables import Scenario, Session, ScenarioType
import json
from typing import Optional
from sqlalchemy import desc, or_


def create_scenario(data: Scenario):
    try:
        db.session.add(data)
        db.session.commit()
        db.session.refresh(data)
        return data
    except Exception as e:
        db.session.rollback()
        raise


def get_all_scenario_types():
    return db.session.query(ScenarioType).all()


def get_all_scenarios(user_id: int, skip: int = 1, limit: int = 10):

    return (
        db.session.query(Scenario)
        .filter((Scenario.user_id == user_id) | (Scenario.user_id == 1))
        .order_by(desc(Scenario.id))
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_scenario_dict(id: int):
    """Get scenario as dict format for API responses"""
    scenario = db.session.query(Scenario).filter(Scenario.id == id).one_or_none()
    if scenario:
        # extra_description is now a string, expected_result is list (JSONB)
        expected_res = scenario.expected_result
        if isinstance(expected_res, str):
            try:
                expected_res = json.loads(expected_res)
            except:
                expected_res = []
        elif expected_res is None:
            expected_res = []

        scenario_data = {
            "id": scenario.id,
            "user_id": scenario.user_id,
            "title": scenario.title or "English Conversation Practice",
            "img_url": scenario.img_url,
            "ai_role": scenario.ai_role or "Conversation Partner",
            "user_role": scenario.user_role or "Student",
            "extra_description": scenario.extra_description or "",
            "expected_result": expected_res if isinstance(expected_res, list) else [],
        }
        return scenario_data
    return None


def update_scenario(id: int, data: Scenario):
    try:
        result = db.session.query(Scenario).filter(Scenario.id == id).update(data)
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise


def get_user_scenarios(user_id: int, skip: int = 1, limit: int = 10):
    return (
        db.session.query(Scenario)
        .filter(Scenario.user_id == user_id)
        .order_by(desc(Scenario.id))
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_system_scenarios(skip: int = 1, limit: int = 10, search: Optional[str] = None):
    query = db.session.query(Scenario).filter(Scenario.user_id == 1)

    # Add search filter if provided
    if search:
        query = query.filter(Scenario.title.ilike(f"%{search}%"))

    return query.order_by(desc(Scenario.id)).offset(skip).limit(limit).all()


def get_scenario(id: int):
    return db.session.query(Scenario).filter(Scenario.id == id).one_or_none()


def delete_scenario(id: int):
    try:
        result = db.session.query(Scenario).filter(Scenario.id == id).delete()
        db.session.commit()
        return result > 0
    except Exception as e:
        db.session.rollback()
        raise


def get_done_scenarios(
    user_id: int, skip: int = 0, limit: int = 10, search: str = None
):
    """Get scenarios that the user has practiced (has at least one session)"""
    query = (
        db.session.query(Scenario)
        .join(Session, Scenario.id == Session.scenario_id)
        .filter(Session.user_id == user_id)
        .filter(Scenario.user_id == 1)
    )

    if search:
        search_filter = or_(
            Scenario.title.ilike(f"%{search}%"),
            Scenario.ai_role.ilike(f"%{search}%"),
            Scenario.user_role.ilike(f"%{search}%"),
        )
        query = query.filter(search_filter)

    return query.distinct().order_by(desc(Scenario.id)).offset(skip).limit(limit).all()


def get_not_practiced_scenarios(
    user_id: int, skip: int = 0, limit: int = 10, search: str = None
):
    """Get system scenarios that the user has NOT practiced (no sessions)"""
    practiced_ids = (
        db.session.query(Session.scenario_id)
        .filter(Session.user_id == user_id)
        .distinct()
        .subquery()
    )

    query = (
        db.session.query(Scenario)
        .filter(Scenario.user_id == 1)
        .filter(~Scenario.id.in_(practiced_ids))
    )

    if search:
        search_filter = or_(
            Scenario.title.ilike(f"%{search}%"),
            Scenario.ai_role.ilike(f"%{search}%"),
            Scenario.user_role.ilike(f"%{search}%"),
        )
        query = query.filter(search_filter)

    return query.order_by(desc(Scenario.id)).offset(skip).limit(limit).all()


def get_scenarios_by_type(
    type_id: int, skip: int = 0, limit: int = 10, search: str = None
):
    query = db.session.query(Scenario).filter(
        (Scenario.type_id == type_id) & (Scenario.user_id == 1)
    )

    if search:
        search_filter = or_(
            Scenario.title.ilike(f"%{search}%"),
            Scenario.ai_role.ilike(f"%{search}%"),
            Scenario.user_role.ilike(f"%{search}%"),
        )
        query = query.filter(search_filter)

    return query.order_by(desc(Scenario.id)).offset(skip).limit(limit).all()


def get_scenario_by_session_id(session_id: int):
    """Get scenario by session ID - tự quản lý database context để hoạt động trong WebSocket"""
    with db():
        return (
            db.session.query(Scenario)
            .filter(Scenario.sessions.any(Session.id == session_id))
            .one_or_none()
        )


def get_scenario_and_session_by_session_id(session_id: int):
    """Get scenario và session trong cùng một query với JOIN để tránh 2 lần query DB"""
    with db():
        # Query cả scenario và session trong 1 query với JOIN
        result = (
            db.session.query(Session, Scenario)
            .join(Scenario, Session.scenario_id == Scenario.id)
            .filter(Session.id == session_id)
            .one_or_none()
        )

        if not result:
            return None, None

        session, scenario = result
        return scenario, session
