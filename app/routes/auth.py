"""Authentication routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
import random

from app.database.db import get_db
from app.database.models import User, Gym
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token, UserRole
from app.utils.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
)
from app.utils.dependencies import get_current_user
from app.services.google_oauth import verify_google_token

router = APIRouter(prefix="/auth", tags=["Authentication"])


def generate_unique_code() -> str:
    """Generate a unique 6-digit code."""
    return str(random.randint(100000, 999999))


class GoogleLoginRequest(BaseModel):
    """Google OAuth login request."""
    token: str


class GoogleAuthResponse(BaseModel):
    """Google auth response."""
    access_token: str
    refresh_token: str
    token_type: str
    is_new_user: bool


def create_tokens_for_user(user: User) -> dict:
    """Create access and refresh tokens for a user."""
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "gym_id": user.gym_id,
        }
    )
    refresh_token = create_refresh_token(
        data={
            "sub": str(user.id),
            "email": user.email,
        }
    )
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/google", response_model=GoogleAuthResponse)
async def google_login(
    data: GoogleLoginRequest,
    db: Session = Depends(get_db),
):
    """Login or register with Google OAuth."""
    # Verify Google token
    google_user = await verify_google_token(data.token)
    
    if not google_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token",
        )
    
    email = google_user.get("email")
    name = google_user.get("name", "")
    
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email not provided by Google",
        )
    
    # Check if user exists
    user = db.query(User).filter(User.email == email).first()
    is_new_user = False
    
    if not user:
        # Create new user without gym - they need to set up gym later
        # Split name into first and last
        name_parts = name.split() if name else []
        first_name = name_parts[0] if name_parts else ""
        last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""
        
        user = User(
            email=email,
            password_hash=get_password_hash("google_oauth_no_password"),
            first_name=first_name,
            last_name=last_name,
            role=UserRole.GYM_OWNER,
            gym_id=None,  # No gym yet - user needs to set it up
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        is_new_user = True
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )
    
    # Generate tokens
    tokens = create_tokens_for_user(user)
    
    return {
        **tokens,
        "is_new_user": is_new_user,
    }


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=Token)
async def register(data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user. Gym owners get a new gym created automatically."""

    # Check if user already exists
    existing_user = db.query(User).filter(User.email == data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Block direct SUPER_ADMIN signup
    if data.role == UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot register as super admin",
        )

    gym_id = data.gym_id

    # For GYM_OWNER, auto-create a gym
    if data.role == UserRole.GYM_OWNER:
        from datetime import datetime, timedelta
        import random
        import string
        # Generate unique 6-digit gym code
        gym_code = ''.join(random.choices(string.digits, k=6))
        while db.query(Gym).filter(Gym.gym_code == gym_code).first():
            gym_code = ''.join(random.choices(string.digits, k=6))
        
        gym = Gym(
            name=f"{data.first_name or 'My'}'s Gym",
            owner_email=data.email,
            gym_code=gym_code,
            subscription_status="trial",
            trial_end=datetime.utcnow() + timedelta(days=30),
        )
        db.add(gym)
        db.commit()
        db.refresh(gym)
        gym_id = gym.id

    # For STAFF/TRAINER, look up gym by gym_code but DON'T assign gym_id yet
    if data.role in [UserRole.STAFF, UserRole.TRAINER]:
        if not data.gym_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Gym code is required for this role",
            )
        # data.gym_id is actually gym_code (string) from the frontend
        gym = db.query(Gym).filter(Gym.gym_code == str(data.gym_id)).first()
        if not gym:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid gym code",
            )
        # Don't set gym_id yet - wait for approval
        gym_id = gym.id

    # Create user
    hashed_password = get_password_hash(data.password)
    # For STAFF/TRAINER, don't assign gym_id yet - wait for approval
    user_gym_id = None if data.role in [UserRole.STAFF, UserRole.TRAINER] else gym_id
    user = User(
        email=data.email,
        password_hash=hashed_password,
        first_name=data.first_name,
        last_name=data.last_name,
        role=data.role,
        gym_id=user_gym_id,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # For non-owner roles, create a staff request (pending approval)
    if data.role in [UserRole.STAFF, UserRole.TRAINER] and gym_id:
        from app.database.models import StaffRequest
        # Get the gym_code from the gym
        gym = db.query(Gym).filter(Gym.id == gym_id).first()
        staff_req = StaffRequest(
            gym_code=gym.gym_code if gym else str(data.gym_id),
            user_id=user.id,
            role=data.role,
            status="pending",
        )
        db.add(staff_req)
        db.commit()

    # Generate tokens
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "gym_id": user.gym_id,
        }
    )
    refresh_token = create_refresh_token(
        data={
            "sub": str(user.id),
            "email": user.email,
        }
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/login", response_model=Token)
async def login(data: UserLogin, db: Session = Depends(get_db)):
    """Login with email and password."""
    
    # Find user by email
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    # Verify password
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )
    
    # Generate tokens
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "gym_id": user.gym_id,
        }
    )
    refresh_token = create_refresh_token(
        data={
            "sub": str(user.id),
            "email": user.email,
        }
    )
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/refresh", response_model=Token)
async def refresh_token(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Refresh access token using refresh token."""
    
    user = db.query(User).filter(User.id == current_user["user_id"]).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    
    # Generate new tokens
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "gym_id": user.gym_id,
        }
    )
    refresh_token = create_refresh_token(
        data={
            "sub": str(user.id),
            "email": user.email,
        }
    )
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get current authenticated user info."""
    user = db.query(User).filter(User.id == current_user["user_id"]).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user
