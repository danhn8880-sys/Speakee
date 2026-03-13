from fastapi import APIRouter
from api.controller import (
    auth_controller,
    user_controller,
    session_controller,
    scenario_controller,
    sentence_controller,
    conversation_controller,
    notification_controller,
    tracking_controller,
    admin_controller,
)

app_router = APIRouter()

app_router.include_router(auth_controller.router, prefix="/auth")
app_router.include_router(user_controller.router, prefix="/user")
app_router.include_router(session_controller.router, prefix="/session")
app_router.include_router(scenario_controller.router, prefix="/scenario")
app_router.include_router(sentence_controller.router, prefix="/sentence")
app_router.include_router(conversation_controller.router, prefix="/conversation")
app_router.include_router(notification_controller.router, prefix="/notifications")
app_router.include_router(tracking_controller.router, prefix="/tracking")
app_router.include_router(admin_controller.router, prefix="/admin")
