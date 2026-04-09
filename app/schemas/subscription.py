"""Subscription schemas."""
from pydantic import BaseModel
from datetime import date


class SubscriptionBase(BaseModel):
    """Base subscription schema."""
    plan_name: str
    price: float
    start_date: date
    end_date: date


class SubscriptionCreate(SubscriptionBase):
    """Subscription creation schema."""
    plan_id: int | None = None


class SubscriptionUpdate(BaseModel):
    """Subscription update schema."""
    plan_name: str | None = None
    price: float | None = None
    start_date: date | None = None
    end_date: date | None = None
    plan_id: int | None = None


class SubscriptionResponse(SubscriptionBase):
    """Subscription response schema."""
    id: int
    gym_id: int
    plan_id: int | None = None

    class Config:
        from_attributes = True
