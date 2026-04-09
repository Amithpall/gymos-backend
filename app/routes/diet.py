"""Diet plan routes for trainers to manage member diets."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database.db import get_db
from app.database.models import DietPlan, Member
from app.schemas.diet import DietPlanCreate, DietPlanUpdate, DietPlanResponse
from app.schemas.user import UserRole
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/diet", tags=["Diet Plans"])


@router.get("/member/{member_id}", response_model=List[DietPlanResponse])
async def get_member_diet_plans(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get diet plans for a member."""
    gym_id = current_user.get("gym_id")
    member = db.query(Member).filter(Member.id == member_id, Member.gym_id == gym_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    plans = db.query(DietPlan).filter(
        DietPlan.member_id == member_id,
        DietPlan.gym_id == gym_id
    ).order_by(DietPlan.created_at.desc()).all()
    
    return plans


@router.post("", status_code=status.HTTP_201_CREATED, response_model=DietPlanResponse)
async def create_diet_plan(
    data: DietPlanCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a diet plan for a member."""
    user_role = current_user.get("role")
    if user_role not in [UserRole.TRAINER, UserRole.GYM_OWNER, UserRole.STAFF]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    gym_id = current_user.get("gym_id")
    user_id = current_user.get("user_id")
    
    member = db.query(Member).filter(Member.id == data.member_id, Member.gym_id == gym_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    plan = DietPlan(
        gym_id=gym_id,
        member_id=data.member_id,
        user_id=user_id,
        title=data.title,
        meals=data.meals,
        notes=data.notes,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.put("/{plan_id}", response_model=DietPlanResponse)
async def update_diet_plan(
    plan_id: int,
    data: DietPlanUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update a diet plan."""
    gym_id = current_user.get("gym_id")
    plan = db.query(DietPlan).filter(DietPlan.id == plan_id, DietPlan.gym_id == gym_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Diet plan not found")
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(plan, key, value)
    
    db.commit()
    db.refresh(plan)
    return plan


@router.delete("/{plan_id}")
async def delete_diet_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Delete a diet plan."""
    gym_id = current_user.get("gym_id")
    plan = db.query(DietPlan).filter(DietPlan.id == plan_id, DietPlan.gym_id == gym_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Diet plan not found")
    
    db.delete(plan)
    db.commit()
    return {"message": "Diet plan deleted"}
