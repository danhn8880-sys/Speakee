"""
Web Push Notification utilities using pywebpush
"""

from pywebpush import webpush, WebPushException
from settings import settings
import json
from datetime import datetime
from module.utils.log import setup_logger

logger = setup_logger(__name__)


async def send_push_notification(
    subscription_dict: dict,
    title: str,
    body: str,
    notification_type: str,
    data: dict = None,
):
    """
    Send web push notification to a single subscription

    Args:
        subscription_dict: Dict with 'endpoint', 'p256dh_key', 'auth_key'
        title: Notification title
        body: Notification body
        notification_type: Type of notification (daily_reminder, achievement, etc.)
        data: Extra data to include in notification

    Returns:
        bool: True if successful, False otherwise
    """

    # Prepare notification payload
    payload = {
        "title": title,
        "body": body,
        "data": {
            "type": notification_type,
            "url": data.get("url", "/") if data else "/",
            "timestamp": datetime.now().isoformat(),
            **(data or {}),
        },
    }

    # Prepare subscription info for pywebpush
    subscription_info = {
        "endpoint": subscription_dict["endpoint"],
        "keys": {
            "p256dh": subscription_dict["p256dh_key"],
            "auth": subscription_dict["auth_key"],
        },
    }

    try:
        # Send push notification
        response = webpush(
            subscription_info=subscription_info,
            data=json.dumps(payload),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": settings.VAPID_CLAIM_EMAIL},
        )

        logger.info(
            f"Push notification sent successfully: {notification_type} to {subscription_dict['endpoint'][:50]}..."
        )
        return True

    except WebPushException as e:
        # Improved error logging to see the actual response body from the push service
        error_msg = f"Push notification failed: {e}"
        if e.response is not None:
            error_msg += (
                f" | Status: {e.response.status_code} | Body: {e.response.text}"
            )
        logger.error(error_msg)

        # If subscription is invalid/expired (410 Gone or 404 Not Found)
        if e.response is not None and e.response.status_code in [404, 410]:
            logger.warning(
                f"Subscription expired/invalid: {subscription_dict['endpoint'][:50]}..."
            )
            return "EXPIRED"

        return False
    except Exception as e:
        logger.error(
            f"Unexpected error sending push notification: {type(e).__name__}: {e}"
        )
        return False


async def send_notification_to_user(
    user_id: int,
    title: str,
    body: str,
    notification_type: str,
    data: dict = None,
    db_session=None,
):
    """
    Send notification to all active subscriptions of a user

    Args:
        user_id: User ID
        title: Notification title
        body: Notification body
        notification_type: Type of notification
        data: Extra data
        db_session: Database session

    Returns:
        int: Number of successful sends
    """
    from module.database.postgre import NotificationSubscription, Notification

    if not db_session:
        raise ValueError("db_session is required")

    # Get all active subscriptions for user
    subscriptions = (
        db_session.query(NotificationSubscription)
        .filter(
            NotificationSubscription.user_id == user_id,
            NotificationSubscription.is_active == True,
        )
        .all()
    )

    if not subscriptions:
        logger.info(f"No active subscriptions for user {user_id}")
        return 0

    # Save notification to history
    notification = Notification(
        user_id=user_id,
        type=notification_type,
        title=title,
        body=body,
        data=data,
        sent_at=datetime.now(),
    )
    db_session.add(notification)
    db_session.commit()

    # Send to all subscriptions
    success_count = 0
    for subscription in subscriptions:
        subscription_dict = {
            "endpoint": subscription.endpoint,
            "p256dh_key": subscription.p256dh_key,
            "auth_key": subscription.auth_key,
        }

        result = await send_push_notification(
            subscription_dict=subscription_dict,
            title=title,
            body=body,
            notification_type=notification_type,
            data=data,
        )

        if result == "EXPIRED":
            # Deactivate expired subscription
            subscription.is_active = False
            db_session.commit()
        elif result:
            success_count += 1

    logger.info(
        f"Sent notification to {success_count}/{len(subscriptions)} subscriptions for user {user_id}"
    )
    return success_count
