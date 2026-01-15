"""
Notification API schemas
"""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class SubscriptionKeys(BaseModel):
    p256dh: str
    auth: str


class SubscribeRequest(BaseModel):
    endpoint: str
    keys: SubscriptionKeys
    user_agent: Optional[str] = None


class NotificationResponse(BaseModel):
    id: int
    type: str
    title: str
    body: str
    is_read: bool
    sent_at: Optional[datetime]

    class Config:
        from_attributes = True


class SendNotificationRequest(BaseModel):
    """For testing purposes"""

    title: str
    body: str
    notification_type: str
    url: Optional[str] = "/"
