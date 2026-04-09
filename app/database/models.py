"""SQLAlchemy database models for multi-tenant Gym SaaS platform."""
from sqlalchemy import Column, Integer, String, Float, DateTime, Date, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.db import Base


class Gym(Base):
    """Gym/Tenant model."""
    __tablename__ = "gyms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    city = Column(String(100), nullable=True)
    owner_email = Column(String(255), nullable=True)
    gym_code = Column(String(6), unique=True, nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Subscription fields
    subscription_status = Column(String(50), default="trial")  # trial, active, expired, locked
    trial_end = Column(DateTime(timezone=True), nullable=True)
    subscription_expiry = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    users = relationship("User", back_populates="gym", cascade="all, delete-orphan")
    members = relationship("Member", back_populates="gym", cascade="all, delete-orphan")
    trainers = relationship("Trainer", back_populates="gym", cascade="all, delete-orphan")
    plans = relationship("Plan", back_populates="gym", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="gym", cascade="all, delete-orphan")
    attendance = relationship("Attendance", back_populates="gym", cascade="all, delete-orphan")
    leads = relationship("Lead", back_populates="gym", cascade="all, delete-orphan")
    subscriptions = relationship("Subscription", back_populates="gym", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="gym", cascade="all, delete-orphan")


class User(Base):
    """User model (staff members for each gym)."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    role = Column(String(50), default="GYM_OWNER")  # SUPER_ADMIN, GYM_OWNER, STAFF, TRAINER
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    gym = relationship("Gym", back_populates="users")


class Member(Base):
    """Member/Gym member model."""
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    member_code = Column(String(6), nullable=True, index=True)  # Short unique code per gym
    name = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    membership_plan = Column(String(255), nullable=True)  # Legacy field
    join_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    status = Column(String(50), default="active")  # active, inactive, suspended
    plan_id = Column(Integer, ForeignKey("plans.id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, default=True)
    trainer_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    gym = relationship("Gym", back_populates="members")
    plan = relationship("Plan", back_populates="members")
    payments = relationship("Payment", back_populates="member", cascade="all, delete-orphan")
    attendance = relationship("Attendance", back_populates="member", cascade="all, delete-orphan")


class Trainer(Base):
    """Trainer model."""
    __tablename__ = "trainers"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    specialization = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    gym = relationship("Gym", back_populates="trainers")


class Plan(Base):
    """Membership Plan model."""
    __tablename__ = "plans"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)
    duration_days = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    gym = relationship("Gym", back_populates="plans")
    members = relationship("Member", back_populates="plan")
    subscriptions = relationship("Subscription", back_populates="plan", cascade="all, delete-orphan")


class Payment(Base):
    """Payment model."""
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False)
    payment_date = Column(DateTime(timezone=True), server_default=func.now())
    payment_method = Column(String(50), nullable=True)
    status = Column(String(50), default="pending")  # pending, completed, failed, refunded
    transaction_id = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    gym = relationship("Gym", back_populates="payments")
    member = relationship("Member", back_populates="payments")


class Attendance(Base):
    """Attendance/Check-in model."""
    __tablename__ = "attendance"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    check_in = Column(DateTime(timezone=True), nullable=True)
    check_out = Column(DateTime(timezone=True), nullable=True)
    date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    gym = relationship("Gym", back_populates="attendance")
    member = relationship("Member", back_populates="attendance")


class Lead(Base):
    """Lead/Prospect model."""
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=False)
    email = Column(String(255), nullable=True)
    source = Column(String(100), nullable=True)  # website, referral, walk-in, etc.
    status = Column(String(50), default="new")  # new, contacted, interested, converted, lost
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    gym = relationship("Gym", back_populates="leads")


class Subscription(Base):
    """Subscription model for member subscriptions."""
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=True)
    plan_id = Column(Integer, ForeignKey("plans.id", ondelete="SET NULL"), nullable=True)
    plan_name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(50), default="active")  # active, expired, cancelled
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    gym = relationship("Gym", back_populates="subscriptions")
    plan = relationship("Plan", back_populates="subscriptions")


class Notification(Base):
    """Notification model."""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=True)
    type = Column(String(50), nullable=True)  # info, success, warning, error
    is_read = Column(Boolean, default=False)
    data = Column(Text, nullable=True)  # JSON data
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    gym = relationship("Gym", back_populates="notifications")


class DietPlan(Base):
    """Diet plan assigned to a member by a trainer."""
    __tablename__ = "diet_plans"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    meals = Column(Text, nullable=True)  # JSON: {breakfast, lunch, dinner, snacks}
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ProgressPhoto(Base):
    """Progress photo for a member."""
    __tablename__ = "progress_photos"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    photo_url = Column(String(1000), nullable=False)
    caption = Column(String(255), nullable=True)
    taken_date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class GymSubscriptionRequest(Base):
    """Payment request from gym owner for subscription."""
    __tablename__ = "gym_subscription_requests"

    id = Column(Integer, primary_key=True, index=True)
    gym_id = Column(Integer, ForeignKey("gyms.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(50), default="pending")  # pending, approved, rejected
    notes = Column(Text, nullable=True)
    requested_at = Column(DateTime(timezone=True), server_default=func.now())
    approved_at = Column(DateTime(timezone=True), nullable=True)
    approved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class GymSubscriptionPlan(Base):
    """Subscription plan for gyms (created by super admin)."""
    __tablename__ = "gym_subscription_plans"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    duration_days = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    description = Column(Text, nullable=True)
    features = Column(Text, nullable=True)  # JSON string
    is_active = Column(Boolean, default=True)
    upi_id = Column(String(100), nullable=True)
    qr_code = Column(Text, nullable=True)  # Base64 QR code image
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class StaffRequest(Base):
    """Staff/trainer signup request for a gym."""
    __tablename__ = "staff_requests"

    id = Column(Integer, primary_key=True, index=True)
    gym_code = Column(String(6), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(50), nullable=False)  # STAFF, TRAINER
    status = Column(String(50), default="pending")  # pending, approved, rejected
    requested_at = Column(DateTime(timezone=True), server_default=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    role = Column(String(50), nullable=False)  # STAFF, TRAINER, MEMBER
    status = Column(String(50), default="pending")  # pending, approved, rejected
    requested_at = Column(DateTime(timezone=True), server_default=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

