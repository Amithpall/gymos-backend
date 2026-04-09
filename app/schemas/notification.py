"""Pydantic schemas for Notification."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class NotificationBase(BaseModel):
    """Base notification schema."""
    title: str
    message: Optional[str] = None
    type: Optional[str] = "info"  # info, success, warning, error


class NotificationCreate(NotificationBase):
    """Schema for creating a notification."""
    gym_id: int
    user_id: Optional[int] = None
    data: Optional[str] = None


class NotificationResponse(NotificationBase):
    """Schema for notification response."""
    id: int
    gym_id: int
    user_id: Optional[int] = None
    is_read: bool
    data: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class NotificationUpdate(BaseModel):
    """Schema for updating a notification."""
    is_read: Optional[bool] = None