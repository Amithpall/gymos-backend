"""Progress photo routes for trainers to manage member progress."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database.db import get_db
from app.database.models import ProgressPhoto, Member
from app.schemas.progress import ProgressPhotoCreate, ProgressPhotoResponse
from app.schemas.user import UserRole
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/progress", tags=["Progress Photos"])


@router.get("/member/{member_id}", response_model=List[ProgressPhotoResponse])
async def get_member_photos(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get progress photos for a member."""
    gym_id = current_user.get("gym_id")
    member = db.query(Member).filter(Member.id == member_id, Member.gym_id == gym_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    photos = db.query(ProgressPhoto).filter(
        ProgressPhoto.member_id == member_id,
        ProgressPhoto.gym_id == gym_id
    ).order_by(ProgressPhoto.taken_date.desc()).all()
    
    return photos


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProgressPhotoResponse)
async def create_progress_photo(
    data: ProgressPhotoCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Upload a progress photo for a member."""
    user_role = current_user.get("role")
    if user_role not in [UserRole.TRAINER, UserRole.GYM_OWNER, UserRole.STAFF]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    gym_id = current_user.get("gym_id")
    user_id = current_user.get("user_id")
    
    member = db.query(Member).filter(Member.id == data.member_id, Member.gym_id == gym_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    photo = ProgressPhoto(
        gym_id=gym_id,
        member_id=data.member_id,
        user_id=user_id,
        photo_url=data.photo_url,
        caption=data.caption,
        taken_date=data.taken_date,
    )
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return photo


@router.delete("/{photo_id}")
async def delete_progress_photo(
    photo_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Delete a progress photo."""
    gym_id = current_user.get("gym_id")
    photo = db.query(ProgressPhoto).filter(ProgressPhoto.id == photo_id, ProgressPhoto.gym_id == gym_id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    
    db.delete(photo)
    db.commit()
    return {"message": "Photo deleted"}
