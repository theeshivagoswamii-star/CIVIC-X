"""Persistent notification delivery service."""

from __future__ import annotations

from sqlalchemy.orm import Session
from ..models import Notification


def create_notification(
    db: Session,
    *,
    user_id: str,
    title: str,
    message: str,
    notif_type: str = "issue_update",
    issue_id: str | None = None,
    channel: str = "in_app",
) -> Notification:
    notif = Notification(
        user_id=user_id,
        issue_id=issue_id,
        title=title,
        message=message,
        type=notif_type,
        channel=channel,
        delivery_status="sent",
    )
    db.add(notif)
    db.flush()
    return notif

