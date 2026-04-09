"""Test script to simulate attendance check-in"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.database.db import SessionLocal
from app.database.models import Member, Attendance, Gym, User
from app.utils.tenant import TenantContext
from app.utils.permissions import has_permission, Permission
from datetime import date, datetime

db = SessionLocal()

# Simulate the request context
current_user = {
    "user_id": 1,
    "email": "amithpall075@gmail.com",
    "role": "GYM_OWNER"
}

# Get gym_id from token or database
gym_id = current_user.get("gym_id")
if not gym_id and current_user.get("user_id"):
    user = db.query(User).filter(User.id == int(current_user.get("user_id"))).first()
    if user:
        gym_id = user.gym_id
        print(f"Found gym_id from database: {gym_id}")

role = current_user.get("role", "MEMBER")
is_super_admin = role == "SUPER_ADMIN"

# Create tenant context
tenant = TenantContext(
    user_id=int(current_user.get("user_id")),
    email=current_user.get("email"),
    role=role,
    gym_id=gym_id
)

print(f"Tenant context: user_id={tenant.user_id}, gym_id={tenant.gym_id}, role={tenant.role}")
print(f"Has permission to create attendance: {has_permission(tenant.role, Permission.CREATE_ATTENDANCE)}")

# Try to check in member ID 1
member_id = 1
member = db.query(Member).filter(
    Member.id == member_id,
    Member.gym_id == gym_id
).first()

if member:
    print(f"Found member: {member.name} (ID: {member.id}, Gym ID: {member.gym_id})")
    
    # Check if already checked in today
    today = date.today()
    existing = db.query(Attendance).filter(
        Attendance.member_id == member_id,
        Attendance.date == today
    ).first()
    
    if existing:
        print(f"Member already checked in today: {existing.check_in}")
    else:
        print("Member not checked in today, creating attendance record...")
        
        # Create attendance record
        attendance = Attendance(
            gym_id=gym_id,
            member_id=member_id,
            date=today,
            check_in=datetime.utcnow(),
        )
        db.add(attendance)
        db.commit()
        db.refresh(attendance)
        print(f"Attendance record created: ID: {attendance.id}, Check-in: {attendance.check_in}")
        
        # Verify it was saved
        check = db.query(Attendance).filter(Attendance.id == attendance.id).first()
        print(f"Verified from database: {check.check_in if check else 'NOT FOUND'}")
else:
    print(f"Member {member_id} not found for gym {gym_id}")
    all_members = db.query(Member).filter(Member.gym_id == gym_id).all()
    print(f"Available members: {[(m.id, m.name) for m in all_members]}")

db.close()
