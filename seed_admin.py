"""Seed script to create super admin user."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database.db import SessionLocal
from app.database.models import User
from app.utils.security import get_password_hash
from app.schemas.user import UserRole


def seed_super_admin():
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == "admin@gymos.com").first()
        if existing:
            print("Super admin already exists.")
            return
        
        admin = User(
            email="admin@gymos.com",
            password_hash=get_password_hash("Admin@123"),
            first_name="Super",
            last_name="Admin",
            role=UserRole.SUPER_ADMIN,
            gym_id=None,
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print("Super admin created: admin@gymos.com / Admin@123")
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_super_admin()
