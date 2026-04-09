"""Attendance routes with multi-tenant security."""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List, Any, Dict
from datetime import date, datetime, timezone

from app.database.db import get_db
from app.database.models import Attendance, Member
from app.schemas.attendance import AttendanceCreate, AttendanceResponse, AttendanceWithMemberResponse, CheckInResponse
from app.schemas.dashboard import AttendanceStatsResponse
from app.services.attendance_service import AttendanceService
from app.utils.tenant import TenantContext, get_tenant_context
from app.utils.permissions import has_permission, Permission

router = APIRouter(prefix="/attendance", tags=["Attendance"])


# Simple check-in endpoint without strict validation
@router.post("/checkin-simple")
async def check_in_simple(
    request: Request,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Simple check-in endpoint."""
    try:
        body = await request.json()
    except Exception:
        body = {}
    
    member_id = body.get("member_id")
    date_str = body.get("date")
    
    # Debug info
    print(f"[DEBUG] checkin-simple called: member_id={member_id}, date={date_str}, tenant.gym_id={tenant.gym_id}")
    
    if not member_id:
        return {"error": "member_id is required", "success": False}
    
    if not tenant.gym_id:
        return {"error": "Gym ID is required", "success": False}
    
    # Parse date
    check_date = date.today()
    if date_str:
        try:
            check_date = datetime.strptime(str(date_str), '%Y-%m-%d').date()
        except:
            pass
    
    # Check if already checked in
    existing = db.query(Attendance).filter(
        Attendance.member_id == member_id,
        Attendance.date == check_date,
        Attendance.gym_id == tenant.gym_id
    ).first()
    
    if existing:
        return {
            "id": existing.id,
            "member_id": existing.member_id,
            "message": "Already checked in",
            "check_in": existing.check_in.isoformat() if existing.check_in else None,
            "success": True
        }
    
    # Create new attendance
    attendance = Attendance(
        gym_id=tenant.gym_id,
        member_id=member_id,
        date=check_date,
        check_in=datetime.utcnow(),
    )
    db.add(attendance)
    db.commit()
    db.refresh(attendance)
    
    return {
        "id": attendance.id,
        "member_id": attendance.member_id,
        "message": "Check-in successful",
        "check_in": attendance.check_in.isoformat() if attendance.check_in else None,
        "success": True
    }


@router.post("/checkin", status_code=status.HTTP_201_CREATED, response_model=CheckInResponse)
async def check_in(
    data: AttendanceCreate,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Check in a member to the gym.
    
    Stores attendance per member per day. If member already checked in today,
    returns the existing attendance record.
    """
    # Check permission
    if not has_permission(tenant.role, Permission.CREATE_ATTENDANCE):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to record attendance",
        )
    
    if not tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gym ID is required",
        )
    
    print(f"[DEBUG CHECKIN] member_id={data.member_id}, gym_id={tenant.gym_id}, checkin_time={data.checkin_time}")
    
    # Verify member exists and belongs to the gym
    member = db.query(Member).filter(
        Member.id == data.member_id,
        Member.gym_id == tenant.gym_id
    ).first()
    
    if not member:
        print(f"[DEBUG CHECKIN] Member not found: id={data.member_id}, gym_id={tenant.gym_id}")
        # Try to get all members for this gym to debug
        all_members = db.query(Member).filter(Member.gym_id == tenant.gym_id).all()
        print(f"[DEBUG CHECKIN] Members in gym: {[(m.id, m.name) for m in all_members]}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found or does not belong to your gym",
        )
    
    print(f"[DEBUG CHECKIN] Found member: {member.name} (id={member.id})")
    
    # Use provided checkin_time or date, default to today
    check_in_time = None
    if data.checkin_time:
        try:
            # Parse the ISO format datetime
            check_in_time = data.checkin_time if isinstance(data.checkin_time, datetime) else datetime.fromisoformat(str(data.checkin_time).replace('Z', '+00:00'))
            # Convert to local date to match date.today() 
            # If datetime has timezone info, convert to local first
            if check_in_time.tzinfo is not None:
                # Has timezone info, convert to local
                import datetime as dt
                local_dt = check_in_time.astimezone()
                check_date = local_dt.date()
            else:
                check_date = check_in_time.date()
        except (ValueError, TypeError):
            check_date = date.today()
            check_in_time = None
    elif data.date:
        try:
            check_date = datetime.strptime(data.date, '%Y-%m-%d').date()
        except ValueError:
            check_date = date.today()
    else:
        check_date = date.today()
    
    # If no specific check_in_time, use current local time (timezone-aware)
    if not check_in_time:
        from datetime import datetime as dt_class, timezone
        # Create a timezone-aware datetime in UTC, then it will be converted to local when needed
        check_in_time = dt_class.now(timezone.utc)
    
    # Check if already checked in on this date
    existing = db.query(Attendance).filter(
        Attendance.member_id == data.member_id,
        Attendance.date == check_date
    ).first()
    
    if existing:
        print(f"[DEBUG CHECKIN] Member already checked in: id={existing.id}, check_in={existing.check_in}")
        return {
            "id": existing.id,
            "member_id": existing.member_id,
            "message": "Member already checked in on this date",
            "check_in": existing.check_in,
        }
    
    # Create new attendance record
    print(f"[DEBUG CHECKIN] Creating attendance: member_id={data.member_id}, gym_id={tenant.gym_id}, date={check_date}, check_in_time={check_in_time}")
    attendance = Attendance(
        gym_id=tenant.gym_id,
        member_id=data.member_id,
        date=check_date,
        check_in=check_in_time,
    )
    db.add(attendance)
    db.commit()
    db.refresh(attendance)
    
    print(f"[DEBUG CHECKIN] Attendance created: id={attendance.id}, member_id={attendance.member_id}, check_in={attendance.check_in}")
    
    return {
        "id": attendance.id,
        "member_id": attendance.member_id,
        "message": "Check-in successful",
        "check_in": attendance.check_in,
    }


@router.get("/today", response_model=List[AttendanceWithMemberResponse])
async def get_today_attendance(
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get all attendance records for today."""
    from app.database.models import Member
    today = date.today()
    
    print(f"[DEBUG GET TODAY] gym_id={tenant.gym_id}, is_super_admin={tenant.is_super_admin}, today={today}")
    
    # Base query - get attendance records with member info
    query = db.query(Attendance, Member.name, Member.member_code).outerjoin(
        Member, Attendance.member_id == Member.id
    ).filter(Attendance.date == today)
    
    # Apply tenant filter 
    if not tenant.is_super_admin and tenant.gym_id:
        query = query.filter(Attendance.gym_id == tenant.gym_id)
    
    # Get attendance records
    results = query.order_by(Attendance.check_in.desc()).all()
    
    print(f"[DEBUG GET TODAY] Found {len(results)} records")
    
    # Format response
    attendance_list = []
    for att, member_name, member_code in results:
        print(f"[DEBUG GET TODAY] Record: id={att.id}, member_id={att.member_id}, member_name={member_name}, check_in={att.check_in}")
        attendance_list.append({
            "id": att.id,
            "gym_id": att.gym_id,
            "member_id": att.member_id,
            "date": att.date,
            "check_in": att.check_in,
            "check_out": att.check_out,
            "member_name": member_name or f"Member #{att.member_id}",
            "member_code": member_code or ""
        })
    
    return attendance_list


@router.get("/stats", response_model=AttendanceStatsResponse)
async def get_attendance_stats(
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get attendance statistics.
    
    Returns today_count, weekly_avg, weekly_total, monthly_total.
    """
    if not has_permission(tenant.role, Permission.VIEW_ATTENDANCE):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view attendance",
        )
    
    if not tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gym ID is required",
        )
    
    stats = AttendanceService.get_attendance_stats(db, tenant.gym_id)
    return stats


@router.get("/member/{member_id}", response_model=List[AttendanceWithMemberResponse])
async def get_member_attendance(
    member_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get attendance history for a specific member."""
    # First verify member belongs to the gym
    member = db.query(Member).filter(
        Member.id == member_id,
        Member.gym_id == tenant.gym_id
    ).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found or does not belong to your gym",
        )
    
    # Get attendance for this member
    attendance = db.query(Attendance).filter(
        Attendance.member_id == member_id,
        Attendance.gym_id == tenant.gym_id
    ).order_by(Attendance.date.desc()).all()
    
    # Add member name to each record
    result = []
    for att in attendance:
        result.append({
            "id": att.id,
            "gym_id": att.gym_id,
            "member_id": att.member_id,
            "date": att.date,
            "check_in": att.check_in,
            "check_out": att.check_out,
            "member_name": member.name,
            "member_code": member.member_code or ""
        })
    return result


@router.get("", response_model=List[AttendanceWithMemberResponse])
async def get_attendance(
    limit: int = 30,
    date_from: str | None = None,
    date_to: str | None = None,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get all attendance records with optional date filter."""
    from app.database.models import Member
    from datetime import timedelta
    
    query = db.query(Attendance, Member.name, Member.member_code).join(
        Member, Attendance.member_id == Member.id
    )
    
    # Apply tenant filter
    if not tenant.is_super_admin and tenant.gym_id:
        query = query.filter(Attendance.gym_id == tenant.gym_id)
    
    # Apply date filters
    if date_from:
        try:
            from_dt = datetime.strptime(date_from, '%Y-%m-%d').date()
            query = query.filter(Attendance.date >= from_dt)
        except ValueError:
            pass
    
    if date_to:
        try:
            to_dt = datetime.strptime(date_to, '%Y-%m-%d').date()
            query = query.filter(Attendance.date <= to_dt)
        except ValueError:
            pass
    
    results = query.order_by(Attendance.date.desc()).limit(limit).all()
    
    # Convert to response format
    attendance_list = []
    for att, member_name, member_code in results:
        attendance_list.append({
            "id": att.id,
            "gym_id": att.gym_id,
            "member_id": att.member_id,
            "date": att.date,
            "check_in": att.check_in,
            "check_out": att.check_out,
            "member_name": member_name,
            "member_code": member_code or ""
        })
    return attendance_list
