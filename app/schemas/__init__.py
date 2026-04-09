"""Pydantic schemas for the application."""
from app.schemas.user import (
    UserCreate,
    UserResponse,
    UserLogin,
    Token,
    TokenData,
)
from app.schemas.member import (
    MemberCreate,
    MemberUpdate,
    MemberResponse,
)
from app.schemas.trainer import (
    TrainerCreate,
    TrainerUpdate,
    TrainerResponse,
)
from app.schemas.plan import (
    PlanCreate,
    PlanUpdate,
    PlanResponse,
)
from app.schemas.payment import (
    PaymentCreate,
    PaymentUpdate,
    PaymentResponse,
    PaymentWithMemberResponse,
)
from app.schemas.attendance import (
    AttendanceCreate,
    AttendanceResponse,
    AttendanceWithMemberResponse,
)
from app.schemas.lead import (
    LeadCreate,
    LeadUpdate,
    LeadResponse,
)
from app.schemas.gym import (
    GymCreate,
    GymUpdate,
    GymResponse,
    AnalyticsResponse,
)
from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionUpdate,
    SubscriptionResponse,
)

__all__ = [
    # User schemas
    "UserCreate",
    "UserResponse", 
    "UserLogin",
    "Token",
    "TokenData",
    # Member schemas
    "MemberCreate",
    "MemberUpdate",
    "MemberResponse",
    # Trainer schemas
    "TrainerCreate",
    "TrainerUpdate",
    "TrainerResponse",
    # Plan schemas
    "PlanCreate",
    "PlanUpdate",
    "PlanResponse",
    # Payment schemas
    "PaymentCreate",
    "PaymentUpdate",
    "PaymentResponse",
    "PaymentWithMemberResponse",
    # Attendance schemas
    "AttendanceCreate",
    "AttendanceResponse",
    "AttendanceWithMemberResponse",
    # Lead schemas
    "LeadCreate",
    "LeadUpdate",
    "LeadResponse",
    # Gym schemas
    "GymCreate",
    "GymUpdate",
    "GymResponse",
    "AnalyticsResponse",
    # Subscription schemas
    "SubscriptionCreate",
    "SubscriptionUpdate",
    "SubscriptionResponse",
]
