"""Payment schemas."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class PaymentBase(BaseModel):
    """Base payment schema."""
    member_id: int
    amount: float
    payment_method: Optional[str] = None
    status: str = "pending"


class PaymentCreate(PaymentBase):
    """Schema for creating a payment."""
    pass


class PaymentUpdate(BaseModel):
    """Schema for updating a payment."""
    amount: Optional[float] = None
    payment_method: Optional[str] = None
    status: Optional[str] = None
    transaction_id: Optional[str] = None


class PaymentResponse(PaymentBase):
    """Schema for payment response."""
    id: int
    gym_id: int
    transaction_id: Optional[str] = None
    payment_date: datetime

    class Config:
        from_attributes = True


class RevenueResponse(BaseModel):
    """Schema for revenue response."""
    total_revenue: float
    monthly_revenue: float
    today_revenue: float = 0.0
    payment_count: int = 0


class PaymentWithMemberResponse(PaymentResponse):
    """Schema for payment response with member info."""
    member_name: Optional[str] = None
    member_code: Optional[str] = None
