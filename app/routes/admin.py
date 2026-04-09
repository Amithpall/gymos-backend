"""Super admin routes for platform management."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime, timedelta

from app.database.db import get_db
from app.database.models import Gym, User, Member, GymSubscriptionRequest
from app.schemas.user import UserRole
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/admin", tags=["Super Admin"])


def require_super_admin(current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Super admin access required")
    return current_user


@router.get("/gyms")
async def list_all_gyms(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """List all gyms with subscription status."""
    gyms = db.query(Gym).order_by(Gym.created_at.desc()).all()
    result = []
    for gym in gyms:
        member_count = db.query(func.count(Member.id)).filter(Member.gym_id == gym.id).scalar() or 0
        owner = db.query(User).filter(User.gym_id == gym.id, User.role == UserRole.GYM_OWNER).first()
        result.append({
            "id": gym.id,
            "name": gym.name,
            "gym_code": gym.gym_code,
            "owner_email": owner.email if owner else gym.owner_email,
            "owner_name": f"{owner.first_name} {owner.last_name}" if owner else "",
            "phone": gym.phone,
            "city": gym.city,
            "subscription_status": gym.subscription_status or "trial",
            "trial_end": gym.trial_end.isoformat() if gym.trial_end else None,
            "subscription_expiry": gym.subscription_expiry.isoformat() if gym.subscription_expiry else None,
            "member_count": member_count,
            "created_at": gym.created_at.isoformat() if gym.created_at else None,
        })
    return result


@router.post("/gyms/{gym_id}/lock")
async def lock_gym(
    gym_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Lock a gym's dashboard."""
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="Gym not found")
    gym.subscription_status = "locked"
    db.commit()
    return {"message": f"Gym '{gym.name}' has been locked"}


@router.post("/gyms/{gym_id}/unlock")
async def unlock_gym(
    gym_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Unlock a gym's dashboard. Calculates from current expiry date if not expired."""
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="Gym not found")
    
    # Calculate new expiry from current expiry date if not expired, otherwise from now
    from datetime import datetime
    if gym.subscription_expiry and gym.subscription_expiry > datetime.utcnow():
        # Current expiry is in the future, extend from there
        new_expiry = gym.subscription_expiry + timedelta(days=30)
    else:
        # Already expired, start from now
        new_expiry = datetime.utcnow() + timedelta(days=30)
    
    gym.subscription_status = "active"
    gym.subscription_expiry = new_expiry
    db.commit()
    return {"message": f"Gym '{gym.name}' has been unlocked for 30 days"}


@router.post("/gyms/{gym_id}/trial")
async def set_trial(
    gym_id: int,
    days: int = 30,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Set or extend trial period for a gym."""
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="Gym not found")
    gym.subscription_status = "trial"
    gym.trial_end = datetime.utcnow() + timedelta(days=days)
    db.commit()
    return {"message": f"Trial set to {days} days for '{gym.name}'"}


@router.get("/subscription-requests")
async def list_subscription_requests(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """List subscription payment requests."""
    query = db.query(GymSubscriptionRequest, Gym.name).join(
        Gym, GymSubscriptionRequest.gym_id == Gym.id
    )
    if status:
        query = query.filter(GymSubscriptionRequest.status == status)
    
    results = query.order_by(GymSubscriptionRequest.requested_at.desc()).all()
    
    return [
        {
            "id": req.id,
            "gym_id": req.gym_id,
            "gym_name": gym_name,
            "amount": req.amount,
            "status": req.status,
            "notes": req.notes,
            "requested_at": req.requested_at.isoformat() if req.requested_at else None,
            "approved_at": req.approved_at.isoformat() if req.approved_at else None,
        }
        for req, gym_name in results
    ]


@router.post("/subscription-requests/{request_id}/approve")
async def approve_subscription_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Approve a subscription payment request."""
    req = db.query(GymSubscriptionRequest).filter(GymSubscriptionRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    
    if req.status != "pending":
        raise HTTPException(status_code=400, detail="Request already processed")
    
    req.status = "approved"
    req.approved_at = datetime.utcnow()
    req.approved_by = current_user.get("user_id")
    
    gym = db.query(Gym).filter(Gym.id == req.gym_id).first()
    if gym:
        gym.subscription_status = "active"
        gym.subscription_expiry = datetime.utcnow() + timedelta(days=30)
    
    db.commit()
    return {"message": "Subscription approved and gym unlocked for 30 days"}


@router.post("/subscription-requests/{request_id}/reject")
async def reject_subscription_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Reject a subscription payment request."""
    req = db.query(GymSubscriptionRequest).filter(GymSubscriptionRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    
    if req.status != "pending":
        raise HTTPException(status_code=400, detail="Request already processed")
    
    req.status = "rejected"
    req.approved_at = datetime.utcnow()
    req.approved_by = current_user.get("user_id")
    
    db.commit()
    return {"message": "Subscription request rejected"}


@router.get("/payment-requests")
async def list_payment_requests(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """List all payment requests for subscription."""
    query = db.query(GymSubscriptionRequest, Gym.name, Gym.gym_code).join(
        Gym, GymSubscriptionRequest.gym_id == Gym.id
    )
    if status:
        query = query.filter(GymSubscriptionRequest.status == status)
    
    results = query.order_by(GymSubscriptionRequest.requested_at.desc()).all()
    
    return [
        {
            "id": req.id,
            "gym_id": req.gym_id,
            "gym_name": gym_name,
            "gym_code": gym_code,
            "amount": req.amount,
            "status": req.status,
            "notes": req.notes,
            "requested_at": req.requested_at.isoformat() if req.requested_at else None,
            "approved_at": req.approved_at.isoformat() if req.approved_at else None,
        }
        for req, gym_name, gym_code in results
    ]


@router.post("/payment-requests/{request_id}/approve")
async def approve_payment_request(
    request_id: int,
    days: int = 30,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Approve a payment request and extend subscription."""
    req = db.query(GymSubscriptionRequest).filter(GymSubscriptionRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    
    if req.status != "pending":
        raise HTTPException(status_code=400, detail="Request already processed")
    
    gym = db.query(Gym).filter(Gym.id == req.gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="Gym not found")
    
    # Calculate new expiry from current expiry or now
    if gym.subscription_expiry and gym.subscription_expiry > datetime.utcnow():
        new_expiry = gym.subscription_expiry + timedelta(days=days)
    else:
        new_expiry = datetime.utcnow() + timedelta(days=days)
    
    gym.subscription_status = "active"
    gym.subscription_expiry = new_expiry
    req.status = "approved"
    req.approved_at = datetime.utcnow()
    req.approved_by = current_user.get("user_id")
    db.commit()
    
    # Notify gym owner
    owner = db.query(User).filter(User.gym_id == gym.id, User.role == UserRole.GYM_OWNER).first()
    if owner:
        notification = Notification(
            gym_id=gym.id,
            user_id=owner.id,
            title="Subscription Approved",
            message=f"Your subscription has been approved! Valid until {new_expiry.strftime('%d/%m/%Y')}",
            type="success"
        )
        db.add(notification)
        db.commit()
    
    return {"message": f"Payment approved. Subscription extended to {new_expiry.strftime('%d/%m/%Y')}"}


@router.post("/payment-requests/{request_id}/reject")
async def reject_payment_request(
    request_id: int,
    reason: str = "Payment verification failed",
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Reject a payment request."""
    req = db.query(GymSubscriptionRequest).filter(GymSubscriptionRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    
    if req.status != "pending":
        raise HTTPException(status_code=400, detail="Request already processed")
    
    req.status = "rejected"
    req.approved_at = datetime.utcnow()
    req.approved_by = current_user.get("user_id")
    req.notes = f"{req.notes}\nRejected: {reason}"
    db.commit()
    
    # Notify gym owner
    gym = db.query(Gym).filter(Gym.id == req.gym_id).first()
    owner = db.query(User).filter(User.gym_id == gym.id, User.role == UserRole.GYM_OWNER).first()
    if owner:
        notification = Notification(
            gym_id=gym.id,
            user_id=owner.id,
            title="Payment Rejected",
            message=f"Your payment was rejected: {reason}. Please contact support.",
            type="error"
        )
        db.add(notification)
        db.commit()
    
    return {"message": "Payment rejected"}


@router.get("/stats")
async def admin_stats(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Get platform-wide statistics."""
    total_gyms = db.query(func.count(Gym.id)).scalar() or 0
    active_gyms = db.query(func.count(Gym.id)).filter(Gym.subscription_status == "active").scalar() or 0
    trial_gyms = db.query(func.count(Gym.id)).filter(Gym.subscription_status == "trial").scalar() or 0
    locked_gyms = db.query(func.count(Gym.id)).filter(Gym.subscription_status == "locked").scalar() or 0
    pending_requests = db.query(func.count(GymSubscriptionRequest.id)).filter(
        GymSubscriptionRequest.status == "pending"
    ).scalar() or 0
    total_members = db.query(func.count(Member.id)).scalar() or 0
    
    return {
        "total_gyms": total_gyms,
        "active_gyms": active_gyms,
        "trial_gyms": trial_gyms,
        "locked_gyms": locked_gyms,
        "pending_requests": pending_requests,
        "total_members": total_members,
    }
