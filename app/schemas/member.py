"""Pydantic schemas for Member."""
from pydantic import BaseModel, EmailStr, field_validator
from datetime import date, datetime
from typing import Optional


class MemberBase(BaseModel):
    """Base member schema."""
    name: str
    phone: str | None = None
    email: EmailStr | None = None
    join_date: date | None = None
    expiry_date: date | None = None
    status: str | None = "active"
    plan_id: int | None = None
    membership_plan: str | None = None


class MemberCreate(MemberBase):
    """Schema for creating a member."""
    gym_id: int | None = None
    
    @field_validator('name')
    def name_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Name cannot be empty')
        return v.strip()


class MemberUpdate(BaseModel):
    """Schema for updating a member."""
    name: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    join_date: date | None = None
    expiry_date: date | None = None
    status: str | None = None
    plan_id: int | None = None
    membership_plan: str | None = None


class MemberResponse(MemberBase):
    """Schema for member response."""
    id: int
    gym_id: int
    member_code: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
