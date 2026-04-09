"""Seed script to create a demo gym with all data."""
import sys
import os

# Add backend to path and set working directory
os.chdir(os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set environment variables from .env before importing settings
from dotenv import load_dotenv
load_dotenv()

from datetime import datetime, timedelta
import random
import json

from app.database.db import SessionLocal
from app.database.models import (
    Gym, User, Member, Trainer, Plan, Payment, Attendance,
    Lead, Subscription, Notification, DietPlan, ProgressPhoto
)
from app.utils.security import get_password_hash
from app.schemas.user import UserRole
from app.utils.id_generator import generate_unique_gym_code, generate_unique_member_id


def generate_demo_gym():
    """Create a complete demo gym with sample data."""
    db = SessionLocal()
    try:
        existing = db.query(Gym).filter(Gym.name == "Iron Paradise Gym").first()
        if existing:
            print("Demo gym already exists. Delete it first or modify script.")
            return

        existing_codes = {g.gym_code for g in db.query(Gym.gym_code).filter(Gym.gym_code.isnot(None)).all() if g.gym_code}
        gym_code = generate_unique_gym_code(existing_codes)
        
        print(f"Creating gym with code: {gym_code}")
        
        gym = Gym(
            name="Iron Paradise Gym",
            phone="+91 9876543210",
            city="Mumbai",
            owner_email="owner@ironparadise.com",
            gym_code=gym_code,
            subscription_status="active",
            trial_end=datetime.now() + timedelta(days=30),
            subscription_expiry=datetime.now() + timedelta(days=365),
        )
        db.add(gym)
        db.commit()
        db.refresh(gym)
        
        existing_member_codes = set()
        existing_user_emails = {u.email for u in db.query(User.email).all()}

        gym_owner = User(
            email="owner@ironparadise.com",
            password_hash=get_password_hash("Demo@123"),
            first_name="Rajesh",
            last_name="Sharma",
            role=UserRole.GYM_OWNER,
            gym_id=gym.id,
            is_active=True,
        )
        db.add(gym_owner)
        
        staff1 = User(
            email="staff@ironparadise.com",
            password_hash=get_password_hash("Demo@123"),
            first_name="Priya",
            last_name="Patel",
            role=UserRole.STAFF,
            gym_id=gym.id,
            is_active=True,
        )
        db.add(staff1)
        
        trainer1 = User(
            email="trainer@ironparadise.com",
            password_hash=get_password_hash("Demo@123"),
            first_name="Vikram",
            last_name="Singh",
            role=UserRole.TRAINER,
            gym_id=gym.id,
            is_active=True,
        )
        db.add(trainer1)
        db.commit()
        db.refresh(trainer1)
        
        trainer2 = User(
            email="trainer2@ironparadise.com",
            password_hash=get_password_hash("Demo@123"),
            first_name="Anita",
            last_name="Desai",
            role=UserRole.TRAINER,
            gym_id=gym.id,
            is_active=True,
        )
        db.add(trainer2)
        db.commit()

        plans_data = [
            {"name": "Monthly Basic", "price": 1500.0, "duration_days": 30, "description": "Basic monthly access"},
            {"name": "Monthly Premium", "price": 2500.0, "duration_days": 30, "description": "Premium with trainer access"},
            {"name": "Quarterly", "price": 4000.0, "duration_days": 90, "description": "3 months package"},
            {"name": "Half Yearly", "price": 7000.0, "duration_days": 180, "description": "6 months package"},
            {"name": "Yearly", "price": 12000.0, "duration_days": 365, "description": "Full year package"},
            {"name": "Yearly VIP", "price": 20000.0, "duration_days": 365, "description": "VIP with personal trainer"},
        ]
        
        plans = []
        for p in plans_data:
            plan = Plan(gym_id=gym.id, **p, is_active=True)
            db.add(plan)
            db.commit()
            db.refresh(plan)
            plans.append(plan)

        trainers_data = [
            {"name": "Vikram Singh", "email": "trainer@ironparadise.com", "phone": "+91 9988776655", "specialization": "Weight Training"},
            {"name": "Anita Desai", "email": "trainer2@ironparadise.com", "phone": "+91 9877887766", "specialization": "Cardio & HIIT"},
            {"name": "Raj Malhotra", "email": "raj@ironparadise.com", "phone": "+91 9766543210", "specialization": "CrossFit"},
        ]
        
        trainers = []
        for t in trainers_data:
            trainer = Trainer(gym_id=gym.id, **t, is_active=True)
            db.add(trainer)
            db.commit()
            db.refresh(trainer)
            trainers.append(trainer)

        member_names = [
            "Amit Kumar", "Sneha Reddy", "Rahul Verma", "Pooja Shah", "Karan Singh",
            "Neha Agarwal", "Sanjay Gupta", "Meera Joshi", "Ajay Kumar", "Kavita Sharma",
            "Deepak Patel", "Riya Sinha", "Arun Banerjee", "Swati Nair", "Vijay Mehta",
            "Anjali Pandey", "Rohit Khanna", "Shweta Iyer", "Milind Desai", "Divya Choudhury"
        ]
        
        member_phones = [
            "9876543210", "9876543211", "9876543212", "9876543213", "9876543214",
            "9876543215", "9876543216", "9876543217", "9876543218", "9876543219",
            "9876543220", "9876543221", "9876543222", "9876543223", "9876543224",
            "9876543225", "9876543226", "9876543227", "9876543228", "9876543229"
        ]
        
        statuses = ["active", "active", "active", "active", "active", "inactive", "expired", "suspended"]
        member_start_date = datetime.now() - timedelta(days=365)
        
        for i in range(20):
            member_code = generate_unique_member_id(existing_member_codes)
            existing_member_codes.add(member_code)
            
            join_date = member_start_date + timedelta(days=random.randint(0, 300))
            plan_idx = i % len(plans)
            days_valid = plans[plan_idx].duration_days
            expiry = join_date + timedelta(days=days_valid)
            
            status = statuses[i % len(statuses)]
            if status == "expired":
                expiry = datetime.now() - timedelta(days=random.randint(1, 30))
            
            member = Member(
                gym_id=gym.id,
                member_code=member_code,
                name=member_names[i],
                phone=f"+91 {member_phones[i]}",
                email=f"{member_names[i].lower().replace(' ', '.')}@email.com",
                membership_plan=plans[plan_idx].name,
                join_date=join_date.date(),
                expiry_date=expiry.date(),
                status=status,
                plan_id=plans[plan_idx].id,
                is_active=status != "suspended",
                trainer_user_id=trainers[i % len(trainers)].id if i < 15 else None,
            )
            db.add(member)
            db.commit()
            db.refresh(member)

            subscription = Subscription(
                gym_id=gym.id,
                member_id=member.id,
                plan_id=plans[plan_idx].id,
                plan_name=plans[plan_idx].name,
                price=plans[plan_idx].price,
                start_date=join_date.date(),
                end_date=expiry.date(),
                status="active" if expiry > datetime.now() else "expired"
            )
            db.add(subscription)
            db.commit()

            payment = Payment(
                gym_id=gym.id,
                member_id=member.id,
                amount=plans[plan_idx].price,
                payment_date=join_date,
                payment_method=random.choice(["cash", "upi", "card", "gpay"]),
                status="completed",
                transaction_id=f"TXN{random.randint(100000, 999999)}"
            )
            db.add(payment)
            db.commit()

            for j in range(random.randint(5, 20)):
                att_date = datetime.now() - timedelta(days=random.randint(1, 90))
                check_in = att_date.replace(hour=random.randint(6, 20), minute=random.randint(0, 59))
                check_out = check_in + timedelta(minutes=random.randint(30, 120))
                
                attendance = Attendance(
                    gym_id=gym.id,
                    member_id=member.id,
                    date=att_date.date(),
                    check_in=check_in,
                    check_out=check_out,
                )
                db.add(attendance)
            db.commit()
            
            if i < 15:
                diet = DietPlan(
                    gym_id=gym.id,
                    member_id=member.id,
                    user_id=trainers[i % len(trainers)].id,
                    title=f"Weekly Diet Plan - Week {random.randint(1, 4)}",
                    meals=json.dumps({
                        "breakfast": "Oats, eggs, banana",
                        "lunch": "Chicken breast, rice, vegetables",
                        "dinner": "Fish, salad, quinoa",
                        "snacks": "Protein shake, nuts"
                    }),
                    notes="Follow this plan strictly. Drink 3L water daily.",
                    is_active=True
                )
                db.add(diet)
                db.commit()
                
                for k in range(random.randint(2, 5)):
                    photo_date = join_date + timedelta(weeks=k*4)
                    progress = ProgressPhoto(
                        gym_id=gym.id,
                        member_id=member.id,
                        user_id=trainers[i % len(trainers)].id,
                        photo_url=f"https://example.com/progress/{member.id}/{k}.jpg",
                        caption=f"Week {k*4} progress photo",
                        taken_date=photo_date.date()
                    )
                    db.add(progress)
                db.commit()

        leads_data = [
            {"name": "Arjun Kapoor", "phone": "+91 9123456789", "email": "arjun.k@email.com", "source": "instagram", "status": "new", "notes": "Interested in monthly plan"},
            {"name": "Zara Sheikh", "phone": "+91 9123456790", "email": "zara.s@email.com", "source": "referral", "status": "contacted", "notes": "Called twice, very interested"},
            {"name": "Manish Tiwari", "phone": "+91 9123456791", "email": "manish.t@email.com", "source": "website", "status": "interested", "notes": "Wants yearly plan"},
            {"name": "Rashmi Das", "phone": "+91 9123456792", "email": "rashmi.d@email.com", "source": "walk-in", "status": "converted", "notes": "Joined as monthly premium"},
            {"name": "Kunal Joshi", "phone": "+91 9123456793", "email": "kunal.j@email.com", "source": "facebook", "status": "lost", "notes": "Went to competitor"},
            {"name": "Preeti Rao", "phone": "+91 9123456794", "email": "preeti.r@email.com", "source": "instagram", "status": "new", "notes": "Asking about yoga classes"},
            {"name": "Siddharth Nair", "phone": "+91 9123456795", "email": "siddharth.n@email.com", "source": "referral", "status": "contacted", "notes": "Friend is a member"},
        ]
        
        for l in leads_data:
            lead = Lead(gym_id=gym.id, **l, notes=l.get("notes"))
            db.add(lead)
        db.commit()

        notifications_data = [
            {"title": "New Member Joined", "message": "Amit Kumar has joined with Monthly Basic plan", "type": "success"},
            {"title": "Payment Received", "message": "Payment of ₹2,500 received from Sneha Reddy", "type": "success"},
            {"title": "Subscription Expiring", "message": "5 members' subscriptions are expiring this week", "type": "warning"},
            {"title": "New Lead Added", "message": "New lead Arjun Kapoor from Instagram", "type": "info"},
            {"title": "Attendance Alert", "message": "Rahul Verma has not visited for 7 days", "type": "warning"},
            {"title": "System Update", "message": "New features added to the dashboard", "type": "info"},
        ]
        
        for n in notifications_data:
            notif = Notification(
                gym_id=gym.id,
                user_id=gym_owner.id,
                title=n["title"],
                message=n["message"],
                type=n["type"],
                is_read=random.choice([True, False])
            )
            db.add(notif)
        db.commit()

        print("\n" + "="*60)
        print("DEMO GYM CREATED SUCCESSFULLY!")
        print("="*60)
        print(f"\nGym: Iron Paradise Gym")
        print(f"Gym Code: {gym_code}")
        print(f"City: Mumbai")
        print(f"\n--- Login Credentials ---")
        print(f"Gym Owner: owner@ironparadise.com / Demo@123")
        print(f"Staff: staff@ironparadise.com / Demo@123")
        print(f"Trainer: trainer@ironparadise.com / Demo@123")
        print(f"\n--- Sample Data ---")
        print(f"Plans: {len(plans)}")
        print(f"Trainers: {len(trainers)}")
        print(f"Members: 20 (with payments, attendance, diet plans)")
        print(f"Leads: {len(leads_data)}")
        print(f"Notifications: {len(notifications_data)}")
        print("\n" + "="*60)

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    generate_demo_gym()