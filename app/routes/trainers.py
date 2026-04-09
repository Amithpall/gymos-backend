"""Trainer routes with multi-tenant security."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database.db import get_db
from app.database.models import Trainer
from app.schemas.trainer import TrainerCreate, TrainerUpdate, TrainerResponse
from app.utils.tenant import TenantContext, get_tenant_context

router = APIRouter(prefix="/trainers", tags=["Trainers"])


@router.get("", response_model=List[TrainerResponse])
async def get_trainers(
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get all trainers for the current gym."""
    query = db.query(Trainer)
    
    # Apply tenant filter
    if not tenant.is_super_admin and tenant.gym_id:
        query = query.filter(Trainer.gym_id == tenant.gym_id)
    
    trainers = query.order_by(Trainer.created_at.desc()).all()
    return trainers


@router.get("/{trainer_id}", response_model=TrainerResponse)
async def get_trainer(
    trainer_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get a specific trainer by ID."""
    trainer = db.query(Trainer).filter(Trainer.id == trainer_id).first()
    
    if not trainer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trainer not found",
        )
    
    # Check tenant access
    if not tenant.is_super_admin and trainer.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    return trainer


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TrainerResponse)
async def create_trainer(
    data: TrainerCreate,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Create a new trainer for the current gym."""
    if tenant.role not in ["GYM_OWNER"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only gym owners can create trainers",
        )
    
    if not tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gym ID is required",
        )
    
    trainer = Trainer(gym_id=tenant.gym_id, **data.model_dump())
    db.add(trainer)
    db.commit()
    db.refresh(trainer)
    return trainer


@router.put("/{trainer_id}", response_model=TrainerResponse)
async def update_trainer(
    trainer_id: int,
    data: TrainerUpdate,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Update a trainer."""
    trainer = db.query(Trainer).filter(Trainer.id == trainer_id).first()
    
    if not trainer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trainer not found",
        )
    
    if not tenant.is_super_admin and trainer.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(trainer, key, value)
    
    db.commit()
    db.refresh(trainer)
    return trainer


@router.delete("/{trainer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trainer(
    trainer_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Delete a trainer."""
    trainer = db.query(Trainer).filter(Trainer.id == trainer_id).first()
    
    if not trainer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trainer not found",
        )
    
    if not tenant.is_super_admin and trainer.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    db.delete(trainer)
    db.commit()
    return None
