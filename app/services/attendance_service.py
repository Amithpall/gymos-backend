"""Attendance service for attendance statistics."""
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, datetime, timedelta

from app.database.models import Attendance, Member


class AttendanceService:
    """Service for attendance-related business logic."""

    @staticmethod
    def get_attendance_stats(db: Session, gym_id: int) -> dict:
        """Get attendance statistics.
        
        Returns:
            dict with today_count, weekly_avg, monthly_total
        """
        today = date.today()
        
        today_count = db.query(func.count(Attendance.id)).filter(
            Attendance.gym_id == gym_id,
            Attendance.date == today
        ).scalar() or 0
        
        start_of_week = today - timedelta(days=today.weekday())
        weekly_total = db.query(func.count(Attendance.id)).filter(
            Attendance.gym_id == gym_id,
            Attendance.date >= start_of_week
        ).scalar() or 0
        
        weekly_avg = round(weekly_total / 7, 1) if weekly_total > 0 else 0.0
        
        start_of_month = date(today.year, today.month, 1)
        monthly_total = db.query(func.count(Attendance.id)).filter(
            Attendance.gym_id == gym_id,
            Attendance.date >= start_of_month
        ).scalar() or 0
        
        return {
            "today_count": today_count,
            "weekly_avg": weekly_avg,
            "weekly_total": weekly_total,
            "monthly_total": monthly_total,
        }

    @staticmethod
    def get_daily_attendance(db: Session, gym_id: int, target_date: date | None = None) -> list:
        """Get attendance for a specific date with member info."""
        if target_date is None:
            target_date = date.today()
        
        results = db.query(
            Attendance,
            Member.name,
            Member.member_code
        ).join(
            Member, Attendance.member_id == Member.id
        ).filter(
            Attendance.gym_id == gym_id,
            Attendance.date == target_date
        ).order_by(Attendance.check_in.desc()).all()
        
        result = []
        for att, member_name, member_code in results:
            result.append({
                "id": att.id,
                "gym_id": att.gym_id,
                "member_id": att.member_id,
                "member_name": member_name,
                "member_code": member_code,
                "date": att.date,
                "check_in": att.check_in,
                "check_out": att.check_out,
            })
        
        return result

    @staticmethod
    def get_member_attendance_history(db: Session, member_id: int, gym_id: int, limit: int = 30) -> list:
        """Get attendance history for a specific member."""
        attendance = db.query(Attendance).filter(
            Attendance.member_id == member_id,
            Attendance.gym_id == gym_id
        ).order_by(Attendance.date.desc()).limit(limit).all()
        
        result = []
        for att in attendance:
            result.append({
                "id": att.id,
                "date": att.date,
                "check_in": att.check_in,
                "check_out": att.check_out,
            })
        
        return result

    @staticmethod
    def get_weekly_trend(db: Session, gym_id: int) -> list:
        """Get attendance trend for the last 7 days."""
        today = date.today()
        
        result = []
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            count = db.query(func.count(Attendance.id)).filter(
                Attendance.gym_id == gym_id,
                Attendance.date == day
            ).scalar() or 0
            
            result.append({
                "date": day.isoformat(),
                "count": count,
            })
        
        return result

    @staticmethod
    def get_member_checkin_status(db: Session, member_id: int, gym_id: int) -> dict:
        """Check if member has checked in today."""
        today = date.today()
        
        attendance = db.query(Attendance).filter(
            Attendance.member_id == member_id,
            Attendance.gym_id == gym_id,
            Attendance.date == today
        ).first()
        
        return {
            "checked_in": attendance is not None,
            "check_in": attendance.check_in if attendance else None,
        }