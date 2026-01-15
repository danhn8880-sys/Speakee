"""
Notification API endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi_sqlalchemy import db
from api.schema.notification_schema import (
    SubscribeRequest,
    NotificationResponse,
    SendNotificationRequest,
)
from api.schema.api_response_schema import MessageResponse
from module.database.postgre import NotificationSubscription, Notification, User
from module.utils.push_notification import send_notification_to_user
from settings import settings
from typing import List

router = APIRouter(tags=["Notifications"])


@router.get("/vapid-public-key")
def get_vapid_public_key():
    """Get VAPID public key for frontend subscription"""
    # Key is already in correct format from web-push
    return {"publicKey": settings.VAPID_PUBLIC_KEY.strip()}


@router.post("/subscribe")
def subscribe_to_notifications(req: Request, data: SubscribeRequest):
    """Subscribe to push notifications"""

    from module.utils.log import setup_logger

    logger = setup_logger(__name__)

    # Debug log
    logger.info(f"Subscribe request from auth_id: {req.state.auth_id}")

    # Check if user exists
    user = db.session.query(User).filter(User.auth_id == req.state.auth_id).first()
    if not user:
        logger.error(f"User {req.state.auth_id} not found in database")
        raise HTTPException(status_code=404, detail="User not found")

    logger.info(f"User found: {user.id} - {user.fullname}")

    # Check if subscription already exists
    existing = (
        db.session.query(NotificationSubscription)
        .filter(NotificationSubscription.endpoint == data.endpoint)
        .first()
    )

    if existing:
        # Update keys if changed
        existing.p256dh_key = data.keys.p256dh
        existing.auth_key = data.keys.auth
        existing.is_active = True
        existing.user_agent = data.user_agent
        existing.user_id = user.id
        logger.info(
            f"Updated existing subscription for endpoint: {data.endpoint[:50]}..."
        )
    else:
        # Create new subscription
        subscription = NotificationSubscription(
            user_id=user.id,
            endpoint=data.endpoint,
            p256dh_key=data.keys.p256dh,
            auth_key=data.keys.auth,
            user_agent=data.user_agent,
        )
        db.session.add(subscription)
        logger.info(f"Created new subscription for user {req.state.auth_id}")

    db.session.commit()

    return MessageResponse(
        status_code=200, is_successful=True, data={"message": "Subscribed successfully"}
    )


@router.post("/unsubscribe")
def unsubscribe_from_notifications(endpoint: str, request: Request):
    """Unsubscribe from push notifications"""

    subscription = (
        db.session.query(NotificationSubscription)
        .filter(
            NotificationSubscription.user_id == request.state.auth_id,
            NotificationSubscription.endpoint == endpoint,
        )
        .first()
    )

    if subscription:
        subscription.is_active = False
        db.session.commit()

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data={"message": "Unsubscribed successfully"},
    )


@router.get("/history", response_model=MessageResponse[List[NotificationResponse]])
def get_notification_history(request: Request, limit: int = 50):
    """Get notification history for current user"""

    notifications = (
        db.session.query(Notification)
        .filter(Notification.user_id == request.state.auth_id)
        .order_by(Notification.sent_at.desc())
        .limit(limit)
        .all()
    )

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data=[NotificationResponse.from_orm(n) for n in notifications],
    )


@router.put("/mark-read/{notification_id}")
def mark_notification_as_read(notification_id: int, request: Request):
    """Mark a notification as read"""

    notification = (
        db.session.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.user_id == request.state.auth_id,
        )
        .first()
    )

    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    from datetime import datetime

    notification.is_read = True
    notification.read_at = datetime.now()
    db.session.commit()

    return MessageResponse(
        status_code=200,
        is_successful=True,
        data={"message": "Notification marked as read"},
    )


@router.post("/test")
async def test_send_notification(req: Request, data: SendNotificationRequest):
    """Test endpoint to send notification to current user"""

    success_count = await send_notification_to_user(
        user_id=req.state.auth_id,
        title=data.title,
        body=data.body,
        notification_type=data.notification_type,
        data={"url": data.url},
        db_session=db.session,
    )

    if success_count > 0:
        return MessageResponse(
            status_code=200,
            is_successful=True,
            data={"message": f"Notification sent to {success_count} device(s)"},
        )
    else:
        return MessageResponse(
            status_code=200,
            is_successful=False,
            data={"message": "No active subscriptions found"},
        )
