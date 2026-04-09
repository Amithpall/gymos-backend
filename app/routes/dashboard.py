"""Dashboard routes for aggregated stats."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database.db import get_db
from app.schemas.dashboard import (
    DashboardStatsResponse,
    AttendanceStatsResponse,
    MemberWithStatusResponse,
)
from app.services.dashboard_service import DashboardService
from app.services.member_service import MemberService
from app.services.attendance_service import AttendanceService
from app.utils.tenant import TenantContext, get_tenant_context
from app.utils.permissions import has_permission, Permission


router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardStatsResponse)
async def get_dashboard(
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get dashboard statistics.
    
    Returns total_members, active_members, expired_members, monthly_revenue.
    """
    if not tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gym ID is required",
        )
    
    stats = DashboardService.get_dashboard_stats(db, tenant.gym_id)
    return stats


@router.get("/analytics", response_model=dict)
async def get_analytics(
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get full analytics data (legacy format for backward compatibility)."""
    if not has_permission(tenant.role, Permission.VIEW_MEMBERS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view analytics",
        )
    
    if not tenant.gym_id:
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
    
    analytics = DashboardService.get_analytics(db, tenant.gym_id)
    return analytics


@router.get("/members/expiring-soon", response_model=List[MemberWithStatusResponse])
async def get_expiring_soon_members(
    days: int = 7,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get members expiring within specified days."""
    if not has_permission(tenant.role, Permission.VIEW_MEMBERS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view members",
        )
    
    if not tenant.gym_id:
        return []
    
    members = DashboardService.get_expiring_soon_members(db, tenant.gym_id, days)
    
    result = []
    for m in members:
        result.append({
            "id": m.id,
            "gym_id": m.gym_id,
            "member_code": m.member_code,
            "name": m.name,
            "phone": m.phone,
            "email": m.email,
            "membership_plan": m.membership_plan,
            "join_date": m.join_date.isoformat() if m.join_date else None,
            "expiry_date": m.expiry_date.isoformat() if m.expiry_date else None,
            "status": MemberService.compute_status(m),
            "plan_id": m.plan_id,
            "is_active": m.is_active,
            "created_at": m.created_at.isoformat(),
        })
    
    return result


@router.get("/members/expired", response_model=List[MemberWithStatusResponse])
async def get_expired_members(
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get all expired members."""
    if not has_permission(tenant.role, Permission.VIEW_MEMBERS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view members",
        )
    
    if not tenant.gym_id:
        return []
    
    members = DashboardService.get_expired_members(db, tenant.gym_id)
    
    result = []
    for m in members:
        result.append({
            "id": m.id,
            "gym_id": m.gym_id,
            "member_code": m.member_code,
            "name": m.name,
            "phone": m.phone,
            "email": m.email,
            "membership_plan": m.membership_plan,
            "join_date": m.join_date.isoformat() if m.join_date else None,
            "expiry_date": m.expiry_date.isoformat() if m.expiry_date else None,
            "status": "expired",
            "plan_id": m.plan_id,
            "is_active": m.is_active,
            "created_at": m.created_at.isoformat(),
        })
    
    return result