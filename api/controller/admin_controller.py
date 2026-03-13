from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from api.service import admin_service
import os

router = APIRouter(tags=["Admin"])

# Setup templates directory
# Assuming the script is in api/controller/admin_controller.py
# templates should be in the root directory
current_dir = os.path.dirname(os.path.abspath(__file__))
templates_path = os.path.join(current_dir, "../../templates")
templates = Jinja2Templates(directory=templates_path)

@router.get("", response_class=HTMLResponse)
async def get_admin_dashboard(
    request: Request, 
    page: int = 1, 
    limit: int = 20
):
    """
    Render the admin dashboard page with pagination.
    """
    skip = (page - 1) * limit
    result = admin_service.get_admin_dashboard_data(skip=skip, limit=limit)
    
    # Calculate pagination details
    total_users = result["total"]
    total_pages = (total_users + limit - 1) // limit
    
    return templates.TemplateResponse(
        "admin/dashboard.html", 
        {
            "request": request, 
            "users_data": result["users"],
            "pagination": {
                "total": total_users,
                "page": page,
                "limit": limit,
                "total_pages": total_pages,
                "has_prev": page > 1,
                "has_next": page < total_pages,
                "prev_page": page - 1,
                "next_page": page + 1
            }
        }
    )


@router.get("/users", response_class=HTMLResponse)
async def get_admin_users(request: Request, page: int = 1, limit: int = 20):
    """
    Render a specialized user management dashboard with raw table information.
    """
    skip = (page - 1) * limit
    result = admin_service.get_detailed_users_list(skip=skip, limit=limit)

    total_users = result["total"]
    total_pages = (total_users + limit - 1) // limit

    return templates.TemplateResponse(
        "admin/users.html",
        {
            "request": request,
            "users": result["users"],
            "pagination": {
                "total": total_users,
                "page": page,
                "limit": limit,
                "total_pages": total_pages,
                "has_prev": page > 1,
                "has_next": page < total_pages,
                "prev_page": page - 1,
                "next_page": page + 1,
            },
        },
    )


@router.get("/sessions", response_class=HTMLResponse)
async def get_admin_sessions(request: Request, page: int = 1, limit: int = 20):
    """
    Render the latest learning sessions dashboard.
    """
    skip = (page - 1) * limit
    result = admin_service.get_latest_sessions(skip=skip, limit=limit)

    total_sessions = result["total"]
    total_pages = (total_sessions + limit - 1) // limit

    return templates.TemplateResponse(
        "admin/sessions.html",
        {
            "request": request,
            "sessions": result["sessions"],
            "pagination": {
                "total": total_sessions,
                "page": page,
                "limit": limit,
                "total_pages": total_pages,
                "has_prev": page > 1,
                "has_next": page < total_pages,
                "prev_page": page - 1,
                "next_page": page + 1,
            },
        },
    )


@router.get("/sessions/{session_id}", response_class=HTMLResponse)
async def get_admin_session_detail(request: Request, session_id: int):
    """
    Render a detailed view for a specific learning session.
    """
    session_data = admin_service.get_session_by_id(session_id)
    if not session_data:
        return HTMLResponse(content="Session not found", status_code=404)

    return templates.TemplateResponse(
        "admin/session_detail.html",
        {
            "request": request,
            "session": session_data,
        },
    )
