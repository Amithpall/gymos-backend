"""Test script to debug attendance check-in issue"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.database.db import SessionLocal, engine, Base
from app.database.models import Member, Attendance, Gym, User
from datetime import date, datetime

db = SessionLocal()

# Get all gyms
gyms = db.query(Gym).all()
print("  Gyms in database:")
for gym in gyms:
    print(f"    ID: {gym.id}, Name: {gym.name}, Email: {gym.owner_email}")

# Get all users
users = db.query(User).all()
print("\n  Users in database:")
for user in users:
    print(f"    ID: {user.id}, Email: {user.email}, Gym ID: {user.gym_id}")

# Get all members
members = db.query(Member).all()
print("\n  Members in database:")
for member in members:
    print(f"    ID: {member.id}, Name: {member.name}, Gym ID: {member.gym_id}")

# Get today's attendance
today = date.today()
attendance_records = db.query(Attendance).filter(Attendance.date == today).all()
print(f"\n  Attendance records for {today}:")
for att in attendance_records:
    print(f"    ID: {att.id}, Member ID: {att.member_id}, Gym ID: {att.gym_id}, Check-in: {att.check_in}")

db.close()
