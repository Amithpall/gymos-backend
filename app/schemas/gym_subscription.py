"""Pydantic schemas for Gym Subscription Plans."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class GymSubscriptionPlanBase(BaseModel):
    """Base subscription plan schema."""
    name: str
    duration_days: int
    price: float
    description: Optional[str] = None
    features: Optional[str] = None  # JSON string of features list
    is_active: bool = True
    upi_id: Optional[str] = None
    qr_code: Optional[str] = None  # Base64 QR code image


class GymSubscriptionPlanCreate(GymSubscriptionPlanBase):
    """Schema for creating a subscription plan."""
    pass


class GymSubscriptionPlanUpdate(BaseModel):
    """Schema for updating a subscription plan."""
    name: Optional[str] = None
    duration_days: Optional[int] = None
    price: Optional[float] = None
    description: Optional[str] = None
    features: Optional[str] = None
    is_active: Optional[bool] = None
    upi_id: Optional[str] = None
    qr_code: Optional[str] = None


class GymSubscriptionPlanResponse(GymSubscriptionPlanBase):
    """Schema for subscription plan response."""
    id: int
    created_at: datetime

    class Config:
        from_attributes = True