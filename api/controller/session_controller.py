from fastapi import APIRouter, Request, Depends
from api.schema.session_schema import (
    SessionRequest,
    UpdateSessionRequest,
    SessionInitResponse,
)
from api.schema.api_response_schema import MessageResponse
from api.service import session_service
from typing import Optional
from datetime import date
from fastapi import Query

router = APIRouter(tags=["Session"])


@router.post("/init", response_model=SessionInitResponse)
def init_session(scenario_id: int, request: Request):
    """
    Initialize session with resume flow.

    Returns:
    - status='prompt_resume': User has active session within 1 minute, prompt to resume
    - status='new': Created new session
    """
    return session_service.init_session(scenario_id, request.state.auth_id)


@router.post("/resume/{session_id}", response_model=SessionInitResponse)
def resume_session(session_id: int, request: Request):
    """Resume an existing session"""
    return session_service.resume_session(session_id, request.state.auth_id)


@router.post("", response_model=MessageResponse)
def create_session(data: SessionRequest, request: Request):
    return session_service.create_session(data, request.state.auth_id)


@router.get("", response_model=MessageResponse)
def get_all_sessions(request: Request, offset: int = 1, limit: int = 10, date: Optional[date] = Query(None, description="Date to track (YYYY-MM-DD)")):
    return session_service.get_all_sessions(request.state.auth_id, offset, limit, date)


@router.get("/byscenario/{id}", response_model=MessageResponse)
def get_session_by_scenario(id: int, request: Request, offset: int = 1, limit: int = 10):
    return session_service.get_sessions_by_scenario_id(id, request.state.auth_id, offset, limit)

@router.get("/by-scenario-type/{type_id}", response_model=MessageResponse)
def get_session_by_scenario_type(type_id: int, request: Request, offset: int = 1, limit: int = 10):
    return session_service.get_sessions_by_scenario_type(type_id, request.state.auth_id, offset, limit)

@router.get("/{id}", response_model=MessageResponse)
def get_session(id: int, request: Request):
    return session_service.get_session(id, request.state.auth_id)

@router.get("/{id}/feedback", response_model=MessageResponse)
async def get_session_feedback(id: int, request: Request):
    return await session_service.get_session_feedback(id, request.state.auth_id)


@router.put("/{id}", response_model=MessageResponse)
def update_session_end_time(id: int, end_time: UpdateSessionRequest, request: Request):
    return session_service.update_session_end_time(id, end_time, request.state.auth_id)


@router.delete("/{id}", response_model=MessageResponse)
def delete_session(id: int, request: Request):
    return session_service.delete_session(id, request.state.auth_id)
