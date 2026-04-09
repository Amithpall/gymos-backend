"""Pydantic schemas for MembershipPlan."""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class PlanBase(BaseModel):
    """Base plan schema."""
    name: str
    price: float
    duration_days: int
    description: Optional[str] = None


class PlanCreate(PlanBase):
    """Schema for creating a plan."""
    pass


class PlanUpdate(BaseModel):
    """Schema for updating a plan."""
    name: Optional[str] = None
    price: Optional[float] = None
    duration_days: Optional[int] = None
    description: Optional[str] = None


class PlanResponse(PlanBase):
    """Schema for plan response."""
    id: int
    gym_id: int
    is_active: bool = True
    created_at: datetime

    class Config:
        from_attributes = True
