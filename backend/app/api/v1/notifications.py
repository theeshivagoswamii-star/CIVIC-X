"""Notifications endpoints (/api/v1/notifications)."""

from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...models import Notification
from ..deps import AuthContext, get_current_auth

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(auth: AuthContext = Depends(get_current_auth), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Notification).where(Notification.user_id == auth.user.id).order_by(Notification.created_at.desc()).limit(50)
    ).scalars().all()
    return [
        {
            "id": n.id,
            "issue_id": n.issue_id,
            "title": n.title,
            "message": n.message,
            "type": n.type,
            "read_at": n.read_at,
            "created_at": n.created_at,
        }
        for n in rows
    ]


@router.post("/{notification_id}/read")
def mark_read(notification_id: str, auth: AuthContext = Depends(get_current_auth), db: Session = Depends(get_db)):
    notif = db.get(Notification, notification_id)
    if not notif or notif.user_id != auth.user.id:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.read_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "read", "id": notif.id}

