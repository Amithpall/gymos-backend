"""Member routes with multi-tenant security."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import date, timedelta
import random
import string

from app.database.db import get_db
from app.database.models import Member
from app.schemas.member import MemberCreate, MemberUpdate, MemberResponse
from app.services.member_service import MemberService
from app.utils.tenant import TenantContext, get_tenant_context
from app.utils.permissions import has_permission, Permission


def generate_member_code(db: Session, gym_id: int, max_attempts: int = 10) -> str:
    """Generate a unique 6-digit numeric member code for the gym."""
    chars = string.digits  # 0-9 only
    for _ in range(max_attempts):
        code = ''.join(random.choices(chars, k=6))
        # Check uniqueness within the gym
        existing = db.query(Member).filter(
            Member.gym_id == gym_id,
            Member.member_code == code
        ).first()
        if not existing:
            return code
    # Fallback: use timestamp-based code
    return ''.join(random.choices(chars, k=6))


router = APIRouter(prefix="/members", tags=["Members"])


@router.get("", response_model=List[dict])
async def get_members(
    search: str | None = None,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get all members for the current gym (filtered by tenant).
    
    Returns members with computed 'status' field (active/expired).
    Supports optional search query parameter.
    """
    # Check permission
    if not has_permission(tenant.role, Permission.VIEW_MEMBERS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view members",
        )
    
    if not tenant.gym_id:
        return []
    
    members = MemberService.get_members_with_status(db, tenant.gym_id, search)
    
    result = []
    for m in members:
        result.append({
            "id": m["id"],
            "gym_id": m["gym_id"],
            "member_code": m["member_code"],
            "name": m["name"],
            "phone": m["phone"],
            "email": m["email"],
            "membership_plan": m["membership_plan"],
            "join_date": m["join_date"].isoformat() if m["join_date"] else None,
            "expiry_date": m["expiry_date"].isoformat() if m["expiry_date"] else None,
            "status": m["status"],
            "plan_id": m["plan_id"],
            "is_active": m["is_active"],
            "created_at": m["created_at"].isoformat(),
        })
    
    return result


@router.get("/{member_id}", response_model=MemberResponse)
async def get_member(
    member_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get a specific member by ID."""
    member = db.query(Member).filter(Member.id == member_id).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )
    
    # Check tenant access
    if not tenant.is_super_admin and member.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    return member


@router.post("", status_code=status.HTTP_201_CREATED, response_model=MemberResponse)
async def create_member(
    data: MemberCreate,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Create a new member for the current gym."""
    # Check permission
    if not has_permission(tenant.role, Permission.CREATE_MEMBERS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to create members",
        )
    
    # SUPER_ADMIN can specify gym_id, otherwise use tenant's gym_id
    gym_id = tenant.gym_id if tenant.gym_id else data.gym_id
    
    if not gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gym ID is required",
        )
    
    # Extract plan_id if provided, otherwise exclude it
    data_dict = data.model_dump(exclude={"gym_id"})
    plan_id = data_dict.pop("plan_id", None)

    # Generate unique member code
    member_code = generate_member_code(db, gym_id)

    member = Member(
        gym_id=gym_id,
        member_code=member_code,
        plan_id=plan_id,
        **data_dict
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.put("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: int,
    data: MemberUpdate,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Update a member."""
    # Check permission
    if not has_permission(tenant.role, Permission.EDIT_MEMBERS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to edit members",
        )
    
    member = db.query(Member).filter(Member.id == member_id).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )
    
    # Check tenant access
    if not tenant.is_super_admin and member.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    # Update fields
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(member, key, value)

    # Auto-reactivate: if expiry_date is now in the future, set status to active
    if member.expiry_date and member.expiry_date >= date.today():
        member.status = "active"
        member.is_active = True

    db.commit()
    db.refresh(member)
    return member


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    member_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Delete a member."""
    # Check permission
    if not has_permission(tenant.role, Permission.DELETE_MEMBERS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to delete members",
        )
    
    member = db.query(Member).filter(Member.id == member_id).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found",
        )
    
    # Check tenant access
    if not tenant.is_super_admin and member.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    db.delete(member)
    db.commit()
    return None
