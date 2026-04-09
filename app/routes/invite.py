"""Invite routes for gym owners to invite staff/trainers, and trainers to add members."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional
import random
import string

from app.database.db import get_db
from app.database.models import User, Member
from app.schemas.user import UserRole
from app.utils.security import get_password_hash
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/invite", tags=["Invite"])


class InviteStaffRequest(BaseModel):
    email: EmailStr
    first_name: str
    last_name: str = ""
    role: str  # STAFF or TRAINER


@router.post("/staff")
async def invite_staff(
    data: InviteStaffRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Invite a staff member or trainer to the gym."""
    if current_user.get("role") != UserRole.GYM_OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only gym owners can invite staff",
        )
    
    gym_id = current_user.get("gym_id")
    if not gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must have a gym to invite staff",
        )
    
    if data.role not in [UserRole.STAFF, UserRole.TRAINER]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only invite STAFF or TRAINER roles",
        )
    
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    temp_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    
    user = User(
        email=data.email,
        password_hash=get_password_hash(temp_password),
        first_name=data.first_name,
        last_name=data.last_name,
        role=data.role,
        gym_id=gym_id,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return {
        "message": f"{data.role} invited successfully",
        "email": data.email,
        "role": data.role,
        "temporary_password": temp_password,
    }


class InviteMemberRequest(BaseModel):
    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None


@router.post("/member", status_code=status.HTTP_201_CREATED)
async def invite_member(
    data: InviteMemberRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Add a member (by trainer, staff, or gym owner)."""
    user_role = current_user.get("role")
    if user_role not in [UserRole.TRAINER, UserRole.STAFF, UserRole.GYM_OWNER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )
    
    gym_id = current_user.get("gym_id")
    if not gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No gym associated",
        )
    
    trainer_id = current_user.get("user_id") if user_role == UserRole.TRAINER else None
    
    member = Member(
        gym_id=gym_id,
        name=data.name,
        email=data.email,
        phone=data.phone,
        trainer_user_id=trainer_id,
        status="active",
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    
    return {
        "message": "Member added successfully",
        "member_id": member.id,
        "member_code": member.member_code,
    }
