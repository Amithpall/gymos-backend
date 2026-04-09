"""Member service for member operations with business logic."""
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from datetime import date, timedelta

from app.database.models import Member, Payment


class MemberService:
    """Service for member-related business logic."""

    @staticmethod
    def compute_status(member: Member) -> str:
        """Compute member status based on expiry date.
        
        Returns:
            'active' if expiry_date is in the future or None, otherwise 'expired'
        """
        if member.status == "suspended":
            return "suspended"
        
        if member.expiry_date is None:
            return "active"
        
        today = date.today()
        if member.expiry_date >= today:
            return "active"
        
        return "expired"

    @staticmethod
    def get_members_with_status(db: Session, gym_id: int, search: str | None = None) -> list:
        """Get all members with computed status field.
        
        Args:
            db: Database session
            gym_id: Gym ID for filtering
            search: Optional search term for filtering
            
        Returns:
            List of members with 'status' field computed
        """
        MemberService._auto_expire_members(db, gym_id)
        
        query = db.query(Member).filter(Member.gym_id == gym_id)
        
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Member.name.ilike(search_term),
                    Member.email.ilike(search_term),
                    Member.member_code.ilike(search_term)
                )
            )
        
        members = query.order_by(Member.created_at.desc()).all()
        
        result = []
        for member in members:
            member_dict = {
                "id": member.id,
                "gym_id": member.gym_id,
                "member_code": member.member_code,
                "name": member.name,
                "phone": member.phone,
                "email": member.email,
                "membership_plan": member.membership_plan,
                "join_date": member.join_date,
                "expiry_date": member.expiry_date,
                "status": MemberService.compute_status(member),
                "plan_id": member.plan_id,
                "is_active": member.is_active,
                "created_at": member.created_at,
            }
            result.append(member_dict)
        
        return result

    @staticmethod
    def get_member_by_id(db: Session, member_id: int, gym_id: int) -> Member | None:
        """Get a single member by ID."""
        member = db.query(Member).filter(
            Member.id == member_id,
            Member.gym_id == gym_id
        ).first()
        
        if member:
            MemberService._auto_expire_members(db, gym_id)
        
        return member

    @staticmethod
    def get_active_members(db: Session, gym_id: int) -> list:
        """Get all active members."""
        MemberService._auto_expire_members(db, gym_id)
        
        return db.query(Member).filter(
            Member.gym_id == gym_id,
            Member.is_active == True,
            Member.status == "active"
        ).order_by(Member.name.asc()).all()

    @staticmethod
    def get_expired_members(db: Session, gym_id: int) -> list:
        """Get all expired members."""
        return db.query(Member).filter(
            Member.gym_id == gym_id,
            Member.status == "expired"
        ).order_by(Member.expiry_date.desc()).all()

    @staticmethod
    def get_expiring_members(db: Session, gym_id: int, days: int = 7) -> list:
        """Get members expiring within specified days."""
        today = date.today()
        return db.query(Member).filter(
            Member.gym_id == gym_id,
            Member.expiry_date >= today,
            Member.expiry_date <= today + timedelta(days=days),
            Member.status == "active"
        ).order_by(Member.expiry_date.asc()).all()

    @staticmethod
    def _auto_expire_members(db: Session, gym_id: int) -> None:
        """Auto-expire members whose expiry date has passed."""
        today = date.today()
        expired_members_query = db.query(Member).filter(
            Member.gym_id == gym_id,
            Member.expiry_date < today,
            Member.status == "active"
        )
        if expired_members_query.count() > 0:
            expired_members_query.update(
                {"status": "expired", "is_active": False},
                synchronize_session=False
            )
            db.commit()

    @staticmethod
    def check_and_reactivate(db: Session, member: Member) -> None:
        """Check if member should be reactivated based on new expiry date."""
        if member.expiry_date and member.expiry_date >= date.today():
            member.status = "active"
            member.is_active = True
            db.commit()