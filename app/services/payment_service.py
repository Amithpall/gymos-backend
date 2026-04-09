"""Payment service for handling payment logic."""
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.models import Payment, Member
from app.schemas.payment import PaymentCreate, PaymentWithMemberResponse


class PaymentService:
    """Service for payment-related operations."""

    @staticmethod
    def create_payment(db: Session, gym_id: int, data: PaymentCreate) -> Payment:
        """Create a new payment record."""
        payment = Payment(gym_id=gym_id, **data.model_dump())
        db.add(payment)
        db.commit()
        db.refresh(payment)
        return payment

    @staticmethod
    def get_payments(db: Session, gym_id: int, skip: int = 0, limit: int = 100) -> list[PaymentWithMemberResponse]:
        """Get all payments for a gym with member details."""
        payments = (
            db.query(Payment)
            .filter(Payment.gym_id == gym_id)
            .order_by(Payment.payment_date.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        
        # Add member details to each payment
        result = []
        for payment in payments:
            member = db.query(Member).filter(Member.id == payment.member_id).first()
            payment_dict = {
                "id": payment.id,
                "member_id": payment.member_id,
                "amount": payment.amount,
                "payment_date": payment.payment_date,
                "payment_method": payment.payment_method,
                "status": payment.status,
                "gym_id": payment.gym_id,
                "member_name": f"{member.first_name} {member.last_name}" if member else "Unknown",
                "member_phone": member.phone if member else "",
            }
            result.append(payment_dict)
        
        return result

    @staticmethod
    def get_payment(db: Session, payment_id: int, gym_id: int) -> Payment | None:
        """Get a specific payment by ID."""
        return db.query(Payment).filter(
            Payment.id == payment_id,
            Payment.gym_id == gym_id
        ).first()

    @staticmethod
    def get_total_revenue(db: Session, gym_id: int) -> float:
        """Get total revenue for a gym."""
        result = db.query(func.sum(Payment.amount)).filter(
            Payment.gym_id == gym_id,
            Payment.status == "completed"
        ).scalar()
        return result or 0.0

    @staticmethod
    def get_payment_summary(db: Session, gym_id: int) -> dict:
        """Get payment summary statistics.
        
        Returns:
            dict with total_revenue, monthly_revenue, pending_payments
        """
        from datetime import date
        
        today = date.today()
        start_of_month = date(today.year, today.month, 1)
        
        total_revenue = db.query(func.sum(Payment.amount)).filter(
            Payment.gym_id == gym_id
        ).scalar() or 0.0
        
        monthly_revenue = db.query(func.sum(Payment.amount)).filter(
            Payment.gym_id == gym_id,
            func.date(Payment.payment_date) >= start_of_month
        ).scalar() or 0.0
        
        pending_payments = db.query(func.count(Payment.id)).filter(
            Payment.gym_id == gym_id,
            Payment.status == "pending"
        ).scalar() or 0
        
        return {
            "total_revenue": float(total_revenue),
            "monthly_revenue": float(monthly_revenue),
            "pending_payments": pending_payments,
        }

    @staticmethod
    def get_revenue_by_period(db: Session, gym_id: int, period: str = "all") -> dict:
        """Get revenue for a specific period."""
        from datetime import date
        
        today = date.today()
        base_filter = [Payment.gym_id == gym_id]
        
        if period == "today":
            today_revenue = db.query(func.sum(Payment.amount)).filter(
                *base_filter,
                func.date(Payment.payment_date) == today
            ).scalar() or 0.0
            
            start_of_month = date(today.year, today.month, 1)
            monthly_revenue = db.query(func.sum(Payment.amount)).filter(
                *base_filter,
                func.date(Payment.payment_date) >= start_of_month
            ).scalar() or 0.0
            
            total_revenue = db.query(func.sum(Payment.amount)).filter(
                *base_filter
            ).scalar() or 0.0
            
            return {
                "today_revenue": float(today_revenue),
                "monthly_revenue": float(monthly_revenue),
                "total_revenue": float(total_revenue),
            }
        
        if period == "month":
            start_of_month = date(today.year, today.month, 1)
            monthly_revenue = db.query(func.sum(Payment.amount)).filter(
                *base_filter,
                func.date(Payment.payment_date) >= start_of_month
            ).scalar() or 0.0
            
            total_revenue = db.query(func.sum(Payment.amount)).filter(
                *base_filter
            ).scalar() or 0.0
            
            return {
                "monthly_revenue": float(monthly_revenue),
                "total_revenue": float(total_revenue),
            }
        
        total_revenue = db.query(func.sum(Payment.amount)).filter(
            *base_filter
        ).scalar() or 0.0
        
        return {
            "total_revenue": float(total_revenue),
        }

    @staticmethod
    def get_payments_with_member(db: Session, gym_id: int, limit: int = 50) -> list:
        """Get payments with member info included."""
        payments = db.query(
            Payment,
            Member.name,
            Member.member_code
        ).join(
            Member, Payment.member_id == Member.id
        ).filter(
            Payment.gym_id == gym_id
        ).order_by(
            Payment.payment_date.desc()
        ).limit(limit).all()
        
        result = []
        for payment, member_name, member_code in payments:
            result.append({
                "id": payment.id,
                "gym_id": payment.gym_id,
                "member_id": payment.member_id,
                "member_name": member_name,
                "member_code": member_code,
                "amount": payment.amount,
                "payment_date": payment.payment_date,
                "payment_method": payment.payment_method,
                "status": payment.status,
                "transaction_id": payment.transaction_id,
            })
        
        return result
