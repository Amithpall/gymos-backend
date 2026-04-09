"""Diet plan schemas."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class DietPlanCreate(BaseModel):
    member_id: int
    title: str
    meals: Optional[str] = None
    notes: Optional[str] = None


class DietPlanUpdate(BaseModel):
    title: Optional[str] = None
    meals: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class DietPlanResponse(BaseModel):
    id: int
    gym_id: int
    member_id: int
    user_id: Optional[int] = None
    title: str
    meals: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
