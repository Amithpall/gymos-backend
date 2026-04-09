"""Staff request routes for gym owners to manage signup requests."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.database.db import get_db
from app.database.models import StaffRequest, User, Gym
from app.schemas.staff_request import StaffRequestResponse
from app.schemas.user import UserRole
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/staff-requests", tags=["Staff Requests"])


def get_gym_code_for_owner(current_user: dict, db: Session) -> str:
    """Get the gym_code for the current gym owner."""
    gym_id = current_user.get("gym_id")
    # Fallback: look up gym_id from user record if not in token
    if not gym_id:
        user_id = current_user.get("user_id") or current_user.get("sub")
        if user_id:
            user = db.query(User).filter(User.id == int(user_id)).first()
            gym_id = user.gym_id if user else None
    if not gym_id:
        raise HTTPException(status_code=400, detail="No gym associated")
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    if not gym or not gym.gym_code:
        raise HTTPException(status_code=400, detail="Gym code not found")
    return gym.gym_code


@router.get("")
async def list_staff_requests(
    req_status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List staff/trainer signup requests for the current gym."""
    if current_user.get("role") != UserRole.GYM_OWNER:
        raise HTTPException(status_code=403, detail="Only gym owners can view requests")
    
    gym_code = get_gym_code_for_owner(current_user, db)
    
    query = db.query(StaffRequest, User).join(
        User, StaffRequest.user_id == User.id
    ).filter(StaffRequest.gym_code == gym_code)
    
    if req_status:
        query = query.filter(StaffRequest.status == req_status)
    
    results = query.order_by(StaffRequest.requested_at.desc()).all()
    
    return [
        {
            "id": req.id,
            "gym_code": req.gym_code,
            "user_id": req.user_id,
            "role": req.role,
            "status": req.status,
            "requested_at": req.requested_at.isoformat() if req.requested_at else None,
            "resolved_at": req.resolved_at.isoformat() if req.resolved_at else None,
            "user_email": user.email,
            "user_name": f"{user.first_name or ''} {user.last_name or ''}".strip(),
        }
        for req, user in results
    ]


@router.post("/{request_id}/approve")
async def approve_staff_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Approve a staff/trainer signup request."""
    if current_user.get("role") != UserRole.GYM_OWNER:
        raise HTTPException(status_code=403, detail="Only gym owners can approve requests")
    
    gym_code = get_gym_code_for_owner(current_user, db)
    gym_id = current_user.get("gym_id")
    if not gym_id:
        user_id = current_user.get("user_id") or current_user.get("sub")
        if user_id:
            user = db.query(User).filter(User.id == int(user_id)).first()
            gym_id = user.gym_id if user else None
    
    req = db.query(StaffRequest).filter(
        StaffRequest.id == request_id,
        StaffRequest.gym_code == gym_code,
        StaffRequest.status == "pending"
    ).first()
    
    if not req:
        raise HTTPException(status_code=404, detail="Request not found or already processed")
    
    req.status = "approved"
    req.resolved_at = datetime.utcnow()
    req.resolved_by = current_user.get("user_id")
    
    # Assign user to gym
    user = db.query(User).filter(User.id == req.user_id).first()
    if user:
        user.gym_id = gym_id
        user.is_active = True
    
    db.commit()
    return {"message": f"Approved {req.role} request"}


@router.post("/{request_id}/reject")
async def reject_staff_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Reject a staff/trainer signup request."""
    if current_user.get("role") != UserRole.GYM_OWNER:
        raise HTTPException(status_code=403, detail="Only gym owners can reject requests")
    
    gym_code = get_gym_code_for_owner(current_user, db)
    
    req = db.query(StaffRequest).filter(
        StaffRequest.id == request_id,
        StaffRequest.gym_code == gym_code,
        StaffRequest.status == "pending"
    ).first()
    
    if not req:
        raise HTTPException(status_code=404, detail="Request not found or already processed")
    
    req.status = "rejected"
    req.resolved_at = datetime.utcnow()
    req.resolved_by = current_user.get("user_id")
    
    db.commit()
    return {"message": f"Rejected {req.role} request"}
