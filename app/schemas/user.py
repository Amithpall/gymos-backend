"""User schemas for authentication."""
from pydantic import BaseModel, EmailStr
from datetime import datetime


# Role constants
class UserRole:
    SUPER_ADMIN = "SUPER_ADMIN"
    GYM_OWNER = "GYM_OWNER"  # Admin
    STAFF = "STAFF"
    TRAINER = "TRAINER"

    # Role hierarchy (higher index = more permissions)
    ROLE_HIERARCHY = {
        TRAINER: 0,
        STAFF: 1,
        GYM_OWNER: 2,
        SUPER_ADMIN: 3,
    }


class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    first_name: str | None = None
    last_name: str | None = None


class UserCreate(UserBase):
    """User registration schema."""
    password: str
    gym_id: int | None = None
    role: str = UserRole.GYM_OWNER


class UserLogin(BaseModel):
    """User login schema."""
    email: EmailStr
    password: str


class UserResponse(UserBase):
    """User response schema."""
    id: int
    role: str
    gym_id: int | None = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    """Token response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Token payload schema."""
    user_id: int | None = None
    email: str | None = None
    role: str | None = None
    gym_id: int | None = None
