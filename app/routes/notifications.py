"""Notification routes for platform notifications."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import List, Optional
from datetime import datetime, timedelta

from app.database.db import get_db
from app.database.models import Notification, Gym, User
from app.schemas.notification import NotificationCreate, NotificationResponse, NotificationUpdate
from app.schemas.user import UserRole
from app.utils.security import decode_access_token
from app.utils.dependencies import get_current_user
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

router = APIRouter(prefix="/notifications", tags=["Notifications"])
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Get current authenticated user from token."""
    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    return payload


def create_notification(db: Session, gym_id: int, title: str, message: str = None, 
                       notification_type: str = "info", user_id: int = None, data: str = None):
    """Helper function to create a notification."""
    notification = Notification(
        gym_id=gym_id,
        user_id=user_id,
        title=title,
        message=message,
        type=notification_type,
        data=data
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


@router.get("", response_model=List[NotificationResponse])
async def list_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List notifications for current user or gym."""
    gym_id = current_user.get("gym_id")
    user_id = current_user.get("sub")
    role = current_user.get("role")
    
    query = db.query(Notification)
    
    # Super admin sees all notifications
    if role == UserRole.SUPER_ADMIN:
        if gym_id:
            query = query.filter(Notification.gym_id == gym_id)
    else:
        # Gym owners and staff see gym notifications or their own
        if gym_id:
            query = query.filter(
                or_(
                    Notification.gym_id == gym_id,
                    Notification.user_id == int(user_id) if user_id else False
                )
            )
        elif user_id:
            query = query.filter(Notification.user_id == int(user_id))
    
    if unread_only:
        query = query.filter(Notification.is_read == False)
    
    notifications = query.order_by(Notification.created_at.desc()).limit(50).all()
    return notifications


@router.get("/unread-count")
async def get_unread_count(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get count of unread notifications."""
    gym_id = current_user.get("gym_id")
    user_id = current_user.get("sub")
    role = current_user.get("role")
    
    query = db.query(func.count(Notification.id)).filter(Notification.is_read == False)
    
    if role == UserRole.SUPER_ADMIN:
        if gym_id:
            query = query.filter(Notification.gym_id == gym_id)
    else:
        if gym_id:
            query = query.filter(
                or_(
                    Notification.gym_id == gym_id,
                    Notification.user_id == int(user_id) if user_id else False
                )
            )
        elif user_id:
            query = query.filter(Notification.user_id == int(user_id))
    
    count = query.scalar() or 0
    return {"unread_count": count}


@router.post("/{notification_id}/read")
async def mark_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Mark a notification as read."""
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    notification.is_read = True
    db.commit()
    return {"message": "Notification marked as read"}


@router.post("/read-all")
async def mark_all_as_read(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Mark all notifications as read."""
    gym_id = current_user.get("gym_id")
    user_id = current_user.get("sub")
    role = current_user.get("role")
    
    query = db.query(Notification).filter(Notification.is_read == False)
    
    if role == UserRole.SUPER_ADMIN:
        if gym_id:
            query = query.filter(Notification.gym_id == gym_id)
    else:
        if gym_id:
            query = query.filter(
                or_(
                    Notification.gym_id == gym_id,
                    Notification.user_id == int(user_id) if user_id else False
                )
            )
        elif user_id:
            query = query.filter(Notification.user_id == int(user_id))
    
    query.update({"is_read": True}, synchronize_session=False)
    db.commit()
    return {"message": "All notifications marked as read"}


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Delete a notification."""
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    db.delete(notification)
    db.commit()
    return {"message": "Notification deleted"}