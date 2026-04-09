"""Subscription request schemas."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class SubscriptionRequestCreate(BaseModel):
    amount: float = 799.0
    notes: Optional[str] = None


class SubscriptionRequestResponse(BaseModel):
    id: int
    gym_id: int
    amount: float
    status: str
    notes: Optional[str] = None
    requested_at: datetime
    approved_at: Optional[datetime] = None
    approved_by: Optional[int] = None

    model_config = {"from_attributes": True}
