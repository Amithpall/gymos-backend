"""Pydantic schemas for Gym."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

from app.schemas.trainer import TrainerResponse
from app.schemas.plan import PlanResponse


class GymBase(BaseModel):
    """Base gym schema."""
    name: str
    owner_email: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None


class GymCreate(GymBase):
    """Schema for creating a gym."""
    pass


class GymUpdate(BaseModel):
    """Schema for updating a gym."""
    name: Optional[str] = None
    owner_email: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None


class GymResponse(GymBase):
    """Schema for gym response."""
    id: int
    gym_code: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Analytics schemas
class AnalyticsResponse(BaseModel):
    """Schema for analytics response."""
    member_count: int
    active_member_count: int = 0
    trainer_count: int
    plan_count: int
    lead_count: int = 0
    today_attendance: int = 0
    today_revenue: float = 0.0
    monthly_revenue: float
    last_month_revenue: float
    expiring_soon: int = 0
    expired_count: int = 0
