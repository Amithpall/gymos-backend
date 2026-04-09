"""Pydantic schemas for Trainer."""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class TrainerBase(BaseModel):
    """Base trainer schema."""
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    specialization: Optional[str] = None


class TrainerCreate(TrainerBase):
    """Schema for creating a trainer."""
    pass


class TrainerUpdate(BaseModel):
    """Schema for updating a trainer."""
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    specialization: Optional[str] = None


class TrainerResponse(TrainerBase):
    """Schema for trainer response."""
    id: int
    gym_id: int
    is_active: bool = True
    created_at: datetime

    class Config:
        from_attributes = True
