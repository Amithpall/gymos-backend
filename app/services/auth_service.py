"""Authentication service."""
from datetime import timedelta
from sqlalchemy.orm import Session

from app.database.models import User, Gym
from app.schemas.user import UserLogin, UserCreate, Token
from app.utils.security import (
    verify_password,
    get_password_hash,
    create_access_token,
)
from app.config import get_settings


# Get settings instance
settings = get_settings()


class AuthService:
    """Service for handling authentication operations."""

    @staticmethod
    def signup(db: Session, data: UserCreate) -> dict:
        """
        Create a new gym and admin user.
        
        This is a transactional operation that creates both the gym
        and the admin user in a single transaction.
        """
        # Check if gym slug exists
        existing_gym = db.query(Gym).filter(Gym.slug == data.slug).first()
        if existing_gym:
            raise ValueError("Gym slug already exists")

        # Check if email exists
        existing_user = db.query(User).filter(User.email == data.email).first()
        if existing_user:
            raise ValueError("Email already exists")

        # Hash password
        hashed_password = get_password_hash(data.password)

        # Create gym and user in transaction
        try:
            gym = Gym(gym_name=data.gym_name, slug=data.slug)
            db.add(gym)
            db.flush()

            user = User(
                gym_id=gym.id,
                name=data.name,
                email=data.email,
                password_hash=hashed_password,
                role="admin",
            )
            db.add(user)
            db.commit()
            db.refresh(gym)
            db.refresh(user)
        except Exception as e:
            db.rollback()
            raise e

        # Generate token
        token = create_access_token(
            data={"sub": str(user.id), "gym_id": gym.id, "role": user.role},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )

        return {
            "message": "Gym and admin created successfully",
            "gym_id": gym.id,
            "token": token,
            "user": user,
        }

    @staticmethod
    def login(db: Session, data: UserLogin) -> Token:
        """Authenticate a user and return a token."""
        user = db.query(User).filter(User.email == data.email).first()

        if not user or not verify_password(data.password, user.password_hash):
            raise ValueError("Invalid credentials")

        token = create_access_token(
            data={"sub": str(user.id), "gym_id": user.gym_id, "role": user.role},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )

        return Token(access_token=token, refresh_token="", token_type="bearer")
