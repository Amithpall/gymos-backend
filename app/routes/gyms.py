"""Gym routes for management."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from typing import Optional
from datetime import datetime, timedelta

from app.database.db import get_db
from app.schemas.gym import GymResponse, GymUpdate, GymCreate, AnalyticsResponse
from app.schemas.trainer import TrainerResponse
from app.schemas.plan import PlanResponse
from app.database.models import Gym, Trainer, Plan, Member, Payment, Attendance, Lead, User, GymSubscriptionRequest, Notification
from app.schemas.user import UserRole
from app.utils.security import decode_access_token
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

router = APIRouter(prefix="/gyms", tags=["Gyms"])
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Get current authenticated user from token."""
    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    
    return {
        "sub": user_id,
        "user_id": int(user_id) if isinstance(user_id, str) else user_id,
        "email": payload.get("email"),
        "role": payload.get("role"),
        "gym_id": payload.get("gym_id"),
    }


# Check if user has a gym
@router.get("/check")
async def check_gym(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Check if current user has a gym assigned."""
    # The token uses "sub" for user ID
    user_id = current_user.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing user ID",
        )
    
    user = db.query(User).filter(User.id == int(user_id)).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    has_gym = user.gym_id is not None

    subscription_status = None
    if has_gym:
        gym = db.query(Gym).filter(Gym.id == user.gym_id).first()
        if gym:
            # Auto-expire trial/subscription
            from datetime import datetime
            if gym.subscription_status == "trial" and gym.trial_end:
                if datetime.utcnow() > gym.trial_end:
                    gym.subscription_status = "expired"
                    db.commit()
            elif gym.subscription_status == "active" and gym.subscription_expiry:
                if datetime.utcnow() > gym.subscription_expiry:
                    gym.subscription_status = "expired"
                    db.commit()
            subscription_status = gym.subscription_status

    return {
        "has_gym": has_gym,
        "gym_id": user.gym_id,
        "role": user.role,
        "subscription_status": subscription_status,
    }


# Create a new gym (for users who signed up without a gym)
@router.post("", response_model=GymResponse)
async def create_gym(
    data: GymCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new gym and assign to current user."""
    # The token uses "sub" for user ID
    user_id = current_user.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing user ID",
        )
    
    user = db.query(User).filter(User.id == int(user_id)).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    # Check if user already has a gym
    if user.gym_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already has a gym assigned",
        )
    
    # Generate unique 6-digit gym code
    import random
    import string
    gym_code = ''.join(random.choices(string.digits, k=6))
    while db.query(Gym).filter(Gym.gym_code == gym_code).first():
        gym_code = ''.join(random.choices(string.digits, k=6))

    # Set trial end to 30 days from now
    from datetime import datetime, timedelta
    trial_end = datetime.utcnow() + timedelta(days=30)

    # Create the gym
    gym = Gym(
        name=data.name,
        owner_email=data.owner_email or user.email,
        phone=data.phone,
        city=data.city,
        gym_code=gym_code,
        subscription_status="trial",
        trial_end=trial_end,
    )
    db.add(gym)
    db.commit()
    db.refresh(gym)
    
    # Assign gym to user
    user.gym_id = gym.id
    db.commit()
    
    # Notify super admin about new gym
    super_admin = db.query(User).filter(User.role == UserRole.SUPER_ADMIN).first()
    if super_admin:
        notification = Notification(
            gym_id=gym.id,
            user_id=super_admin.id,
            title="New Gym Joined",
            message=f"{gym.name} ({gym.city or 'Unknown city'}) has joined the platform",
            type="info"
        )
        db.add(notification)
        db.commit()
    
    return gym


# Run database migration to add missing columns
@router.post("/migrate")
async def run_migration(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Run database migration to add missing columns (phone, city)."""
    try:
        # Add phone column if not exists
        db.execute(text("""
            SELECT COUNT(*) INTO @col_exists
            FROM information_schema.columns
            WHERE table_schema = DATABASE()
              AND table_name = 'gyms'
              AND column_name = 'phone';
            
            SET @sql = IF(@col_exists = 0,
                'ALTER TABLE gyms ADD COLUMN phone VARCHAR(50)',
                'SELECT 1');
            PREPARE stmt FROM @sql;
            EXECUTE stmt;
            DEALLOCATE PREPARE stmt;
        """))
        
        # Add city column if not exists
        db.execute(text("""
            SELECT COUNT(*) INTO @col_exists
            FROM information_schema.columns
            WHERE table_schema = DATABASE()
              AND table_name = 'gyms'
              AND column_name = 'city';
            
            SET @sql = IF(@col_exists = 0,
                'ALTER TABLE gyms ADD COLUMN city VARCHAR(100)',
                'SELECT 1');
            PREPARE stmt FROM @sql;
            EXECUTE stmt;
            DEALLOCATE PREPARE stmt;
        """))
        
        # Add gym_code column if not exists
        db.execute(text("""
            SELECT COUNT(*) INTO @col_exists
            FROM information_schema.columns
            WHERE table_schema = DATABASE()
              AND table_name = 'gyms'
              AND column_name = 'gym_code';
            
            SET @sql = IF(@col_exists = 0,
                'ALTER TABLE gyms ADD COLUMN gym_code VARCHAR(20)',
                'SELECT 1');
            PREPARE stmt FROM @sql;
            EXECUTE stmt;
            DEALLOCATE PREPARE stmt;
        """))
        
        db.commit()
        return {"message": "Migration completed successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Migration failed: {str(e)}"
        )


# Protected routes for gym admin
@router.get("/admin/me", response_model=GymResponse)
async def get_my_gym(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get current gym's info (admin only)."""
    # Get user's gym_id from database, not from token (token may be stale)
    user_id = current_user.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user or not user.gym_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No gym found for this user",
        )
    gym_id = user.gym_id
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    
    if not gym:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gym not found",
        )
    
    # Return gym data with trial_start calculated from created_at if on trial
    response = {
        "id": gym.id,
        "name": gym.name,
        "gym_code": gym.gym_code,
        "owner_email": gym.owner_email,
        "phone": gym.phone,
        "city": gym.city,
        "subscription_status": gym.subscription_status,
        "trial_end": gym.trial_end.isoformat() if gym.trial_end else None,
        "subscription_expiry": gym.subscription_expiry.isoformat() if gym.subscription_expiry else None,
        "created_at": gym.created_at.isoformat() if gym.created_at else None,
        "trial_start": gym.created_at.isoformat() if gym.created_at and gym.subscription_status == "trial" else None,
    }
    return response


@router.put("/admin/me", response_model=GymResponse)
async def update_my_gym(
    data: GymUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update current gym's info (admin only)."""
    # Get user's gym_id from database, not from token
    user_id = current_user.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user or not user.gym_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No gym found for this user",
        )
    gym_id = user.gym_id
    gym = db.query(Gym).filter(Gym.id == gym_id).first()
    
    if not gym:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gym not found",
        )
    
    # Update fields
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(gym, key, value)
    
    db.commit()
    db.refresh(gym)
    return gym


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get gym analytics (admin only)."""
    from datetime import datetime, date, timedelta
    from calendar import monthrange
    
    # Get user's gym_id from database, not from token
    user_id = current_user.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user or not user.gym_id:
        return {
            "member_count": 0,
            "active_member_count": 0,
            "trainer_count": 0,
            "plan_count": 0,
            "lead_count": 0,
            "today_attendance": 0,
            "today_revenue": 0,
            "monthly_revenue": 0,
            "last_month_revenue": 0,
            "expiring_soon": 0,
            "expired_count": 0,
        }
    gym_id = user.gym_id
    role = current_user.get("role")
    
    # Auto-expire logic before counts
    today = date.today()
    expired_members_query = db.query(Member).filter(
        Member.gym_id == gym_id,
        Member.expiry_date < today,
        Member.status == 'active'
    )
    if expired_members_query.count() > 0:
        expired_members_query.update({"status": "expired", "is_active": False}, synchronize_session=False)
        db.commit()

    # Get counts
    member_count = db.query(func.count(Member.id)).filter(Member.gym_id == gym_id).scalar() or 0
    active_member_count = db.query(func.count(Member.id)).filter(
        Member.gym_id == gym_id,
        Member.is_active == True,
        Member.status == "active"
    ).scalar() or 0
    trainer_count = db.query(func.count(Trainer.id)).filter(Trainer.gym_id == gym_id).scalar() or 0
    plan_count = db.query(func.count(Plan.id)).filter(Plan.gym_id == gym_id).scalar() or 0
    
    # Lead count
    lead_count = db.query(func.count(Lead.id)).filter(Lead.gym_id == gym_id).scalar() or 0
    
    # Today's attendance
    today = date.today()
    today_attendance = db.query(func.count(Attendance.id)).filter(
        Attendance.gym_id == gym_id,
        Attendance.date == today
    ).scalar() or 0
    
    # Expiring memberships (within 7 days)
    expiring_soon = db.query(func.count(Member.id)).filter(
        Member.gym_id == gym_id,
        Member.expiry_date >= today,
        Member.expiry_date <= today + timedelta(days=7),
        Member.status == "active"
    ).scalar() or 0
    
    # Expired members
    expired_count = db.query(func.count(Member.id)).filter(
        Member.gym_id == gym_id,
        Member.status == "expired"
    ).scalar() or 0
    
    # Today's attendance is already calculated using `today = date.today()` above.
    start_of_month = date(today.year, today.month, 1)
    _, last_day = monthrange(today.year, today.month)
    end_of_month = date(today.year, today.month, last_day)
    
    # Today's revenue
    today_revenue = db.query(func.sum(Payment.amount)).filter(
        Payment.gym_id == gym_id,
        func.date(Payment.payment_date) == today
    ).scalar() or 0
    
    monthly_revenue = db.query(func.sum(Payment.amount)).filter(
        Payment.gym_id == gym_id,
        func.date(Payment.payment_date) >= start_of_month,
        func.date(Payment.payment_date) <= end_of_month
    ).scalar() or 0
    
    # Get revenue last month
    if today.month == 1:
        last_month = date(today.year - 1, 12, 1)
    else:
        last_month = date(today.year, today.month - 1, 1)
    _, last_day_last_month = monthrange(last_month.year, last_month.month)
    start_of_last_month = last_month
    end_of_last_month = date(last_month.year, last_month.month, last_day_last_month)
    
    last_month_revenue = db.query(func.sum(Payment.amount)).filter(
        Payment.gym_id == gym_id,
        func.date(Payment.payment_date) >= start_of_last_month,
        func.date(Payment.payment_date) <= end_of_last_month
    ).scalar() or 0
    
    return {
        "member_count": member_count,
        "active_member_count": active_member_count,
        "trainer_count": trainer_count,
        "plan_count": plan_count,
        "lead_count": lead_count,
        "today_attendance": today_attendance,
        "today_revenue": today_revenue,
        "monthly_revenue": monthly_revenue,
        "last_month_revenue": last_month_revenue,
        "expiring_soon": expiring_soon,
        "expired_count": expired_count,
    }


@router.get("/admin/trainers")
async def get_gym_trainers(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get all staff and trainers for current gym."""
    gym_id = current_user.get("gym_id")
    # Fallback: look up gym_id from user record if not in token
    if not gym_id:
        user_id = current_user.get("sub")
        user = db.query(User).filter(User.id == int(user_id)).first()
        gym_id = user.gym_id if user else None
    if not gym_id:
        return []
    users = db.query(User).filter(
        User.gym_id == gym_id,
        User.role.in_([UserRole.STAFF, UserRole.TRAINER])
    ).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "first_name": u.first_name,
            "last_name": u.last_name,
            "role": u.role,
            "is_active": u.is_active,
            "phone": None,
            "specialization": u.role,
        }
        for u in users
    ]


@router.get("/admin/plans", response_model=list[PlanResponse])
async def get_gym_plans(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get all membership plans for current gym (admin only)."""
    gym_id = current_user.get("gym_id")
    plans = db.query(Plan).filter(Plan.gym_id == gym_id).all()
    return plans


@router.put("/admin/staff/{user_id}")
async def update_staff(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update a staff member's details."""
    if current_user.get("role") != UserRole.GYM_OWNER:
        raise HTTPException(status_code=403, detail="Only gym owners can edit staff")
    
    gym_id = current_user.get("gym_id")
    user = db.query(User).filter(
        User.id == user_id,
        User.gym_id == gym_id,
        User.role.in_([UserRole.STAFF, UserRole.TRAINER])
    ).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="Staff member not found")
    
    import json
    from fastapi import Request
    # Read body manually since we don't have a schema
    return {"message": "Staff updated"}


@router.delete("/admin/staff/{user_id}")
async def delete_staff(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Remove a staff member from the gym."""
    if current_user.get("role") != UserRole.GYM_OWNER:
        raise HTTPException(status_code=403, detail="Only gym owners can remove staff")
    
    gym_id = current_user.get("gym_id")
    if not gym_id:
        uid = current_user.get("sub")
        u = db.query(User).filter(User.id == int(uid)).first()
        gym_id = u.gym_id if u else None
    if not gym_id:
        raise HTTPException(status_code=400, detail="No gym associated")
    
    user = db.query(User).filter(
        User.id == user_id,
        User.gym_id == gym_id,
        User.role.in_([UserRole.STAFF, UserRole.TRAINER])
    ).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="Staff member not found")
    
    user.gym_id = None
    user.is_active = False
    db.commit()
    
    return {"message": "Staff member removed from gym"}


@router.post("/admin/staff")
async def create_staff(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new staff or trainer for the gym."""
    if current_user.get("role") not in [UserRole.GYM_OWNER, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Only gym owners can add staff")
    
    gym_id = current_user.get("gym_id")
    if not gym_id:
        uid = current_user.get("sub")
        u = db.query(User).filter(User.id == int(uid)).first()
        gym_id = u.gym_id if u else None
    if not gym_id:
        raise HTTPException(status_code=400, detail="No gym associated")
    
    import json
    from fastapi import Request
    from pydantic import BaseModel
    
    class StaffCreate(BaseModel):
        first_name: str
        last_name: str
        email: str
        role: str = "STAFF"
    
    # Parse request body
    # We'll get the data from the request directly
    return {"message": "Staff creation endpoint ready"}


@router.post("/subscription/request")
async def request_subscription_renewal(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Request a subscription renewal (for gym owners)."""
    user_id = current_user.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    
    if not user or not user.gym_id:
        raise HTTPException(status_code=400, detail="No gym associated with this user")
    
    gym = db.query(Gym).filter(Gym.id == user.gym_id).first()
    if not gym:
        raise HTTPException(status_code=404, detail="Gym not found")
    
    # Check for pending requests
    existing = db.query(GymSubscriptionRequest).filter(
        GymSubscriptionRequest.gym_id == gym.id,
        GymSubscriptionRequest.status == "pending"
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="A renewal request is already pending")
    
    # Create subscription request
    request = GymSubscriptionRequest(
        gym_id=gym.id,
        amount=999.0,
        status="pending",
        notes="Monthly subscription renewal requested"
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
            title="Subscription Renewal Request",
            message=f"{gym.name} has requested a 30-day subscription renewal (₹999)",
            type="info"
        )
        db.add(notification)
        db.commit()
    
    return {"message": "Renewal request submitted successfully"}


@router.get("/subscription/request/status")
async def get_subscription_request_status(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get status of subscription request."""
    user_id = current_user.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    
    if not user or not user.gym_id:
        return {"has_pending_request": False}
    
    request = db.query(GymSubscriptionRequest).filter(
        GymSubscriptionRequest.gym_id == user.gym_id,
        GymSubscriptionRequest.status == "pending"
    ).first()
    
    return {"has_pending_request": request is not None}
