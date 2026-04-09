"""Payment routes with multi-tenant security."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from datetime import datetime, date

from app.database.db import get_db
from app.database.models import Payment, Member
from app.schemas.payment import PaymentCreate, PaymentUpdate, PaymentResponse, RevenueResponse
from app.schemas.dashboard import PaymentSummaryResponse
from app.services.payment_service import PaymentService
from app.utils.tenant import TenantContext, get_tenant_context
from app.utils.permissions import has_permission, Permission

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get("", response_model=List[PaymentResponse])
async def get_payments(
    limit: int = 50,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get all payments for the current gym."""
    # Check permission
    if not has_permission(tenant.role, Permission.VIEW_PAYMENTS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view payments",
        )
    
    query = db.query(Payment)
    
    # Apply tenant filter
    if not tenant.is_super_admin and tenant.gym_id:
        query = query.filter(Payment.gym_id == tenant.gym_id)
    
    payments = query.order_by(Payment.payment_date.desc()).limit(limit).all()
    return payments


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get a specific payment by ID."""
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )
    
    if not tenant.is_super_admin and payment.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    return payment


@router.post("", status_code=status.HTTP_201_CREATED, response_model=PaymentResponse)
async def create_payment(
    data: PaymentCreate,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Create a new payment for a member."""
    # Check permission
    if not has_permission(tenant.role, Permission.CREATE_PAYMENTS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to create payments",
        )
    
    if not tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gym ID is required",
        )
    
    # Verify member exists and belongs to the gym
    member = db.query(Member).filter(
        Member.id == data.member_id,
        Member.gym_id == tenant.gym_id
    ).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found or does not belong to your gym",
        )
    
    payment = Payment(gym_id=tenant.gym_id, **data.model_dump())
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/member/{member_id}", response_model=List[PaymentResponse])
async def get_member_payments(
    member_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get payment history for a specific member."""
    # Verify member belongs to the gym
    member = db.query(Member).filter(
        Member.id == member_id,
        Member.gym_id == tenant.gym_id
    ).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found or does not belong to your gym",
        )
    
    # Get payments for this member
    payments = db.query(Payment).filter(
        Payment.member_id == member_id,
        Payment.gym_id == tenant.gym_id
    ).order_by(Payment.payment_date.desc()).all()
    
    return payments


@router.get("/revenue", response_model=RevenueResponse)
async def get_revenue(
    period: str = "all",  # today, month, all
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get revenue statistics for the gym."""
    if not has_permission(tenant.role, Permission.VIEW_PAYMENTS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view payments",
        )
    
    if not tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gym ID is required",
        )
    
    today = date.today()
    start_of_month = date(today.year, today.month, 1)
    
    # Base query for all completed payments (safely omitting status='completed' if unimplemented)
    base_filter = [
        Payment.gym_id == tenant.gym_id
    ]
    
    # Calculate based on period
    if period == "today":
        # Today's revenue
        today_result = db.query(func.sum(Payment.amount)).filter(
            *base_filter,
            func.date(Payment.payment_date) == today
        ).scalar()
        today_revenue = float(today_result) if today_result else 0.0
        
        # Monthly revenue
        monthly_result = db.query(func.sum(Payment.amount)).filter(
            *base_filter,
            func.date(Payment.payment_date) >= start_of_month
        ).scalar()
        monthly_revenue = float(monthly_result) if monthly_result else 0.0
        
        # Total revenue
        total_result = db.query(func.sum(Payment.amount)).filter(*base_filter).scalar()
        total_revenue = float(total_result) if total_result else 0.0
        
        return {
            "today_revenue": today_revenue,
            "monthly_revenue": monthly_revenue,
            "total_revenue": total_revenue,
        }
    
    # Monthly revenue (default)
    monthly_result = db.query(func.sum(Payment.amount)).filter(
        *base_filter,
        func.date(Payment.payment_date) >= start_of_month
    ).scalar()
    monthly_revenue = float(monthly_result) if monthly_result else 0.0
    
    # Total revenue
    total_result = db.query(func.sum(Payment.amount)).filter(*base_filter).scalar()
    total_revenue = float(total_result) if total_result else 0.0
    
    # Today's revenue
    today_result = db.query(func.sum(Payment.amount)).filter(
        *base_filter,
        func.date(Payment.payment_date) == today
    ).scalar()
    today_revenue = float(today_result) if today_result else 0.0
    
    # Count of completed payments
    payment_count = db.query(func.count(Payment.id)).filter(
        *base_filter
    ).scalar() or 0
    
    return {
        "today_revenue": today_revenue,
        "monthly_revenue": monthly_revenue,
        "total_revenue": total_revenue,
        "payment_count": payment_count,
    }


@router.get("/summary", response_model=PaymentSummaryResponse)
async def get_payment_summary(
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get payment summary statistics.
    
    Returns total_revenue, monthly_revenue, pending_payments.
    """
    if not has_permission(tenant.role, Permission.VIEW_PAYMENTS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view payments",
        )
    
    if not tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gym ID is required",
        )
    
    summary = PaymentService.get_payment_summary(db, tenant.gym_id)
    return summary


@router.put("/{payment_id}", response_model=PaymentResponse)
async def update_payment(
    payment_id: int,
    data: PaymentUpdate,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Update a payment (e.g., change status)."""
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )
    
    if not tenant.is_super_admin and payment.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(payment, key, value)
    
    db.commit()
    db.refresh(payment)
    return payment
