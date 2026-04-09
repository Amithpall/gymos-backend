"""Attendance schemas."""
from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import Optional


class AttendanceCreate(BaseModel):
    """Schema for creating attendance."""
    member_id: int
    checkin_time: Optional[datetime] = None
    date: Optional[str] = None
    
    model_config = {"strict": False, "extra": "ignore"}


class AttendanceResponse(BaseModel):
    """Schema for attendance response."""
    id: int
    gym_id: int
    member_id: int
    date: date
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None

    model_config = {"from_attributes": True}


class CheckInResponse(BaseModel):
    """Schema for check-in response."""
    id: int
    member_id: int
    message: str
    check_in: Optional[datetime] = None


class AttendanceWithMemberResponse(AttendanceResponse):
    """Schema for attendance response with member info."""
    member_name: Optional[str] = None
