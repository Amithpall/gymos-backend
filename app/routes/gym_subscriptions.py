"""Gym subscription plans routes for super admin."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import List, Optional
from datetime import datetime, timedelta

from app.database.db import get_db
from app.database.models import GymSubscriptionPlan, GymSubscriptionRequest, Gym, User, Notification
from app.schemas.gym_subscription import (
    GymSubscriptionPlanCreate, 
    GymSubscriptionPlanResponse,
    GymSubscriptionPlanUpdate
)
from app.schemas.user import UserRole
from app.utils.dependencies import get_current_user
from app.utils.security import decode_access_token
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

router = APIRouter(prefix="/subscription-plans", tags=["Subscription Plans"])


def require_super_admin(current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Super admin access required")
    return current_user


@router.get("", response_model=List[GymSubscriptionPlanResponse])
async def list_subscription_plans(
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all subscription plans."""
    # Check if user is authenticated
    if not current_user or not current_user.get("sub"):
        # Return empty list for unauthenticated users
        return []
    
    query = db.query(GymSubscriptionPlan)
    if active_only:
        query = query.filter(GymSubscriptionPlan.is_active == True)
    plans = query.order_by(GymSubscriptionPlan.price.asc()).all()
    return plans


@router.post("", response_model=GymSubscriptionPlanResponse)
async def create_subscription_plan(
    plan: GymSubscriptionPlanCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Create a new subscription plan."""
    existing = db.query(GymSubscriptionPlan).filter(
        GymSubscriptionPlan.name == plan.name
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400, 
            detail="A plan with this name already exists"
        )
    
    db_plan = GymSubscriptionPlan(
        name=plan.name,
        duration_days=plan.duration_days,
        price=plan.price,
        description=plan.description,
        features=plan.features,
        is_active=plan.is_active
    )
    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)
    return db_plan


@router.put("/{plan_id}", response_model=GymSubscriptionPlanResponse)
async def update_subscription_plan(
    plan_id: int,
    plan_update: GymSubscriptionPlanUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Update a subscription plan."""
    db_plan = db.query(GymSubscriptionPlan).filter(
        GymSubscriptionPlan.id == plan_id
    ).first()
    
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    update_data = plan_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_plan, key, value)
    
    db.commit()
    db.refresh(db_plan)
    return db_plan


@router.delete("/{plan_id}")
async def delete_subscription_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Delete (deactivate) a subscription plan."""
    db_plan = db.query(GymSubscriptionPlan).filter(
        GymSubscriptionPlan.id == plan_id
    ).first()
    
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    db_plan.is_active = False
    db.commit()
    return {"message": "Plan deleted"}


@router.post("/{plan_id}/activate")
async def activate_subscription_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    """Activate a subscription plan."""
    db_plan = db.query(GymSubscriptionPlan).filter(
        GymSubscriptionPlan.id == plan_id
    ).first()
    
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    db_plan.is_active = True
    db.commit()
    return {"message": "Plan activated"}


# Payment request endpoints

@router.post("/request")
async def request_subscription(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Request a subscription with payment (for gym owners)."""
    user_id = current_user.get("user_id")
    
    if not user_id:
        raise HTTPException(status_code=400, detail="Not authenticated")
    
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user or not user.gym_id:
        raise HTTPException(status_code=400, detail="No gym associated with this user")
    
    gym = db.query(Gym).filter(Gym.id == user.gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="Gym not found")
    
    plan = db.query(GymSubscriptionPlan).filter(
        GymSubscriptionPlan.id == plan_id,
        GymSubscriptionPlan.is_active == True
    ).first()
    
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # Check for pending request
    existing = db.query(GymSubscriptionRequest).filter(
        GymSubscriptionRequest.gym_id == gym.id,
        GymSubscriptionRequest.status == "pending"
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="A payment request is already pending approval")
    
    # Create payment request
    request = GymSubscriptionRequest(
        gym_id=gym.id,
        amount=plan.price,
        status="pending",
        notes=f"Subscription: {plan.name} ({plan.duration_days} days) - ₹{plan.price}"
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    
    # Notify super admin
    super_admin = db.query(User).filter(User.role == UserRole.SUPER_ADMIN).first()
    if super_admin:
        notification = Notification(
            gym_id=gym.id,
            user_id=super_admin.id,
            title="Pending Payment Approval",
            message=f"{gym.name} requested {plan.name} (₹{plan.price}) - Awaiting UTR verification",
            type="warning"
        )
        db.add(notification)
        db.commit()
    
    return {
        "request_id": request.id,
        "plan": plan,
        "message": "Payment request created. Please make payment and submit UTR."
    }


@router.get("/request/status")
async def get_request_status(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get pending payment request status for current gym."""
    user_id = current_user.get("user_id")
    
    if not user_id:
        return {"has_pending": False}
    
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user or not user.gym_id:
        return {"has_pending": False}
    
    request = db.query(GymSubscriptionRequest).filter(
        GymSubscriptionRequest.gym_id == user.gym_id,
        GymSubscriptionRequest.status == "pending"
    ).first()
    
    if not request:
        return {"has_pending": False}
    
    plan = db.query(GymSubscriptionPlan).first()  # Get any active plan for display
    return {
        "has_pending": True,
        "request_id": request.id,
        "amount": request.amount,
        "notes": request.notes,
        "requested_at": request.requested_at.isoformat() if request.requested_at else None,
    }


@router.post("/request/{request_id}/submit-utr")
async def submit_utr(
    request_id: int,
    utr: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Submit UTR after making payment."""
    user_id = current_user.get("user_id")
    
    if not user_id:
        raise HTTPException(status_code=400, detail="Not authenticated")
    
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user or not user.gym_id:
        raise HTTPException(status_code=400, detail="No gym associated")
    
    payment_request = db.query(GymSubscriptionRequest).filter(
        GymSubscriptionRequest.id == request_id,
        GymSubscriptionRequest.gym_id == user.gym_id
    ).first()
    
    if not payment_request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    if payment_request.status != "pending":
        raise HTTPException(status_code=400, detail="Request already processed")
    
    payment_request.notes = f"{payment_request.notes}\nUTR: {utr}"
    db.commit()
    
    # Notify super admin
    gym = db.query(Gym).filter(Gym.id == user.gym_id).first()
    super_admin = db.query(User).filter(User.role == UserRole.SUPER_ADMIN).first()
    if super_admin:
        notification = Notification(
            gym_id=user.gym_id,
            user_id=super_admin.id,
            title="UTR Submitted",
            message=f"{gym.name} submitted UTR: {utr} - Please verify payment",
            type="info"
        )
        db.add(notification)
        db.commit()
    
    return {"message": "UTR submitted successfully. Awaiting approval."}