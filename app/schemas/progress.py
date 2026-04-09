"""Progress photo schemas."""
from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional


class ProgressPhotoCreate(BaseModel):
    member_id: int
    photo_url: str
    caption: Optional[str] = None
    taken_date: date


class ProgressPhotoResponse(BaseModel):
    id: int
    gym_id: int
    member_id: int
    user_id: Optional[int] = None
    photo_url: str
    caption: Optional[str] = None
    taken_date: date
    created_at: datetime

    model_config = {"from_attributes": True}
