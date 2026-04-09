"""Lead routes with multi-tenant security."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database.db import get_db
from app.database.models import Lead
from app.schemas.lead import LeadCreate, LeadUpdate, LeadResponse
from app.utils.tenant import TenantContext, get_tenant_context
from app.utils.permissions import has_permission, Permission

router = APIRouter(prefix="/leads", tags=["Leads"])


@router.get("", response_model=List[LeadResponse])
async def get_leads(
    status: str | None = None,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get all leads for the current gym."""
    # Check permission
    if not has_permission(tenant.role, Permission.VIEW_LEADS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view leads",
        )
    
    query = db.query(Lead)
    
    # Apply tenant filter
    if not tenant.is_super_admin and tenant.gym_id:
        query = query.filter(Lead.gym_id == tenant.gym_id)
    
    # Filter by status if provided
    if status:
        query = query.filter(Lead.status == status)
    
    leads = query.order_by(Lead.created_at.desc()).all()
    return leads


@router.get("/pipeline", response_model=dict)
async def get_leads_pipeline(
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get leads grouped by status for pipeline view."""
    if not has_permission(tenant.role, Permission.VIEW_LEADS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view leads",
        )
    
    query = db.query(Lead)
    
    if not tenant.is_super_admin and tenant.gym_id:
        query = query.filter(Lead.gym_id == tenant.gym_id)
    
    leads = query.all()
    
    # Group by status
    pipeline = {
        "new": [],
        "contacted": [],
        "interested": [],
        "trial_booked": [],
        "converted": [],
        "lost": []
    }
    
    for lead in leads:
        status_key = lead.status.lower().replace(" ", "_")
        if status_key in pipeline:
            pipeline[status_key].append(lead)
    
    return pipeline


@router.get("/{lead_id}", response_model=LeadResponse)
async def get_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Get a specific lead by ID."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found",
        )
    
    if not tenant.is_super_admin and lead.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    return lead


@router.post("", status_code=status.HTTP_201_CREATED, response_model=LeadResponse)
async def create_lead(
    data: LeadCreate,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Create a new lead for the current gym."""
    # Check permission
    if not has_permission(tenant.role, Permission.CREATE_LEADS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to create leads",
        )
    
    if not tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gym ID is required",
        )
    
    lead = Lead(gym_id=tenant.gym_id, **data.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


@router.put("/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: int,
    data: LeadUpdate,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Update a lead."""
    # Check permission
    if not has_permission(tenant.role, Permission.EDIT_LEADS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to edit leads",
        )
    
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found",
        )
    
    if not tenant.is_super_admin and lead.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(lead, key, value)
    
    db.commit()
    db.refresh(lead)
    return lead


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    tenant: TenantContext = Depends(get_tenant_context),
):
    """Delete a lead."""
    # Check permission
    if not has_permission(tenant.role, Permission.DELETE_LEADS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to delete leads",
        )
    
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found",
        )
    
    if not tenant.is_super_admin and lead.gym_id != tenant.gym_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    db.delete(lead)
    db.commit()
    return None
