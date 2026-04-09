"""Pydantic schemas for Lead."""
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional


class LeadBase(BaseModel):
    """Base lead schema."""
    name: str
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    source: Optional[str] = None
    notes: Optional[str] = None


class LeadCreate(LeadBase):
    """Schema for creating a lead."""
    pass


class LeadUpdate(BaseModel):
    """Schema for updating a lead."""
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    source: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None


class LeadResponse(LeadBase):
    """Schema for lead response."""
    id: int
    gym_id: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
