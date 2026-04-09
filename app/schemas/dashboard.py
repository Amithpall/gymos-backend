"""Dashboard schemas for API responses."""
from pydantic import BaseModel


class DashboardStatsResponse(BaseModel):
    """Schema for dashboard stats response."""
    total_members: int
    active_members: int
    expired_members: int
    monthly_revenue: float


class AttendanceStatsResponse(BaseModel):
    """Schema for attendance stats response."""
    today_count: int
    weekly_avg: float
    weekly_total: int
    monthly_total: int


class PaymentSummaryResponse(BaseModel):
    """Schema for payment summary response."""
    total_revenue: float
    monthly_revenue: float
    pending_payments: int


class MemberWithStatusResponse(BaseModel):
    """Schema for member with computed status."""
    id: int
    gym_id: int
    member_code: str | None = None
    name: str
    phone: str | None = None
    email: str | None = None
    membership_plan: str | None = None
    join_date: str | None = None
    expiry_date: str | None = None
    status: str
    plan_id: int | None = None
    is_active: bool
    created_at: str