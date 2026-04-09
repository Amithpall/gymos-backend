"""Subscription routes for gym owners to manage their subscription."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.database.models import Gym, GymSubscriptionRequest
from app.schemas.subscription_request import SubscriptionRequestCreate, SubscriptionRequestResponse
from app.schemas.user import UserRole
from app.utils.dependencies import get_current_user
from datetime import datetime

router = APIRouter(prefix="/subscription", tags=["Subscription"])

UPI_ID = "clutchr@slc"
SUBSCRIPTION_AMOUNT = 799.0


@router.get("/status")
async def get_subscription_status(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get current gym's subscription status."""
    gym_id = current_user.get("gym_id")
    if not gym_id:
        raise HTTPException(status_code=400, detail="No gym associated")
    
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="Gym not found")
    
    # Check if trial has expired
    if gym.subscription_status == "trial" and gym.trial_end:
        if datetime.utcnow() > gym.trial_end:
            gym.subscription_status = "expired"
            db.commit()
    
    # Check if subscription has expired
    if gym.subscription_status == "active" and gym.subscription_expiry:
        if datetime.utcnow() > gym.subscription_expiry:
            gym.subscription_status = "expired"
            db.commit()
    
    return {
        "gym_id": gym.id,
        "gym_name": gym.name,
        "subscription_status": gym.subscription_status or "trial",
        "trial_end": gym.trial_end.isoformat() if gym.trial_end else None,
        "subscription_expiry": gym.subscription_expiry.isoformat() if gym.subscription_expiry else None,
        "upi_id": UPI_ID,
        "amount": SUBSCRIPTION_AMOUNT,
    }


@router.post("/request", status_code=status.HTTP_201_CREATED)
async def request_subscription(
    data: SubscriptionRequestCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Request a subscription after making payment via UPI."""
    gym_id = current_user.get("gym_id")
    if not gym_id:
        raise HTTPException(status_code=400, detail="No gym associated")
    
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="Gym not found")
    
    # Check for existing pending request
    existing = db.query(GymSubscriptionRequest).filter(
        GymSubscriptionRequest.gym_id == gym_id,
        GymSubscriptionRequest.status == "pending"
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="You already have a pending payment request")
    
    req = GymSubscriptionRequest(
        gym_id=gym_id,
        amount=data.amount or SUBSCRIPTION_AMOUNT,
        notes=data.notes,
        status="pending",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    
    return {
        "message": "Payment request submitted. Super admin will verify and approve.",
        "request_id": req.id,
        "amount": req.amount,
        "status": req.status,
    }


@router.get("/plans")
async def get_subscription_plans():
    """Get available subscription plans."""
    return [
        {
            "id": 1,
            "name": "Monthly Plan",
            "price": SUBSCRIPTION_AMOUNT,
            "duration_days": 30,
            "upi_id": UPI_ID,
        }
    ]
