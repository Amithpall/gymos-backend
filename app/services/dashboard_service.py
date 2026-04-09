"""Dashboard service for aggregated statistics."""
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, timedelta
from calendar import monthrange

from app.database.models import Member, Payment, Attendance, Trainer, Plan, Lead


class DashboardService:
    """Service for dashboard statistics."""

    @staticmethod
    def get_dashboard_stats(db: Session, gym_id: int) -> dict:
        """Get comprehensive dashboard statistics.
        
        Returns:
            dict with total_members, active_members, expired_members, monthly_revenue
        """
        today = date.today()
        
        DashboardService._auto_expire_members(db, gym_id, today)
        
        total_members = db.query(func.count(Member.id)).filter(
            Member.gym_id == gym_id
        ).scalar() or 0
        
        active_members = db.query(func.count(Member.id)).filter(
            Member.gym_id == gym_id,
            Member.is_active == True,
            Member.status == "active"
        ).scalar() or 0
        
        expired_members = db.query(func.count(Member.id)).filter(
            Member.gym_id == gym_id,
            Member.status == "expired"
        ).scalar() or 0
        
        start_of_month = date(today.year, today.month, 1)
        monthly_revenue = db.query(func.sum(Payment.amount)).filter(
            Payment.gym_id == gym_id,
            func.date(Payment.payment_date) >= start_of_month
        ).scalar() or 0.0
        
        return {
            "total_members": total_members,
            "active_members": active_members,
            "expired_members": expired_members,
            "monthly_revenue": float(monthly_revenue),
        }

    @staticmethod
    def get_analytics(db: Session, gym_id: int) -> dict:
        """Get full analytics data (legacy format for backward compatibility)."""
        today = date.today()
        
        DashboardService._auto_expire_members(db, gym_id, today)
        
        member_count = db.query(func.count(Member.id)).filter(
            Member.gym_id == gym_id
        ).scalar() or 0
        
        active_member_count = db.query(func.count(Member.id)).filter(
            Member.gym_id == gym_id,
            Member.is_active == True,
            Member.status == "active"
        ).scalar() or 0
        
        trainer_count = db.query(func.count(Trainer.id)).filter(
            Trainer.gym_id == gym_id
        ).scalar() or 0
        
        plan_count = db.query(func.count(Plan.id)).filter(
            Plan.gym_id == gym_id
        ).scalar() or 0
        
        lead_count = db.query(func.count(Lead.id)).filter(
            Lead.gym_id == gym_id
        ).scalar() or 0
        
        today_attendance = db.query(func.count(Attendance.id)).filter(
            Attendance.gym_id == gym_id,
            Attendance.date == today
        ).scalar() or 0
        
        start_of_month = date(today.year, today.month, 1)
        
        monthly_revenue = db.query(func.sum(Payment.amount)).filter(
            Payment.gym_id == gym_id,
            func.date(Payment.payment_date) >= start_of_month
        ).scalar() or 0.0
        
        last_month = today.month - 1 if today.month > 1 else 12
        last_month_year = today.year if today.month > 1 else today.year - 1
        _, last_day_last_month = monthrange(last_month_year, last_month)
        start_of_last_month = date(last_month_year, last_month, 1)
        end_of_last_month = date(last_month_year, last_month, last_day_last_month)
        
        last_month_revenue = db.query(func.sum(Payment.amount)).filter(
            Payment.gym_id == gym_id,
            func.date(Payment.payment_date) >= start_of_last_month,
            func.date(Payment.payment_date) <= end_of_last_month
        ).scalar() or 0.0
        
        expiring_soon = db.query(func.count(Member.id)).filter(
            Member.gym_id == gym_id,
            Member.expiry_date >= today,
            Member.expiry_date <= today + timedelta(days=7),
            Member.status == "active"
        ).scalar() or 0
        
        expired_count = db.query(func.count(Member.id)).filter(
            Member.gym_id == gym_id,
            Member.status == "expired"
        ).scalar() or 0
        
        today_revenue = db.query(func.sum(Payment.amount)).filter(
            Payment.gym_id == gym_id,
            func.date(Payment.payment_date) == today
        ).scalar() or 0.0
        
        return {
            "member_count": member_count,
            "active_member_count": active_member_count,
            "trainer_count": trainer_count,
            "plan_count": plan_count,
            "lead_count": lead_count,
            "today_attendance": today_attendance,
            "today_revenue": float(today_revenue),
            "monthly_revenue": float(monthly_revenue),
            "last_month_revenue": float(last_month_revenue),
            "expiring_soon": expiring_soon,
            "expired_count": expired_count,
        }

    @staticmethod
    def _auto_expire_members(db: Session, gym_id: int, today: date) -> None:
        """Auto-expire members whose expiry date has passed."""
        expired_members_query = db.query(Member).filter(
            Member.gym_id == gym_id,
            Member.expiry_date < today,
            Member.status == "active"
        )
        if expired_members_query.count() > 0:
            expired_members_query.update({"status": "expired", "is_active": False}, synchronize_session=False)
            db.commit()

    @staticmethod
    def get_expiring_soon_members(db: Session, gym_id: int, days: int = 7) -> list:
        """Get members expiring within specified days."""
        today = date.today()
        return db.query(Member).filter(
            Member.gym_id == gym_id,
            Member.expiry_date >= today,
            Member.expiry_date <= today + timedelta(days=days),
            Member.status == "active"
        ).order_by(Member.expiry_date.asc()).all()

    @staticmethod
    def get_expired_members(db: Session, gym_id: int) -> list:
        """Get all expired members."""
        return db.query(Member).filter(
            Member.gym_id == gym_id,
            Member.status == "expired"
        ).order_by(Member.expiry_date.desc()).all()