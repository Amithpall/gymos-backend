"""Tenant dependency for multi-tenant data isolation."""
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.utils.dependencies import get_current_user
from app.schemas.user import UserRole


class TenantContext:
    """Tenant context containing gym_id and user info."""
    
    def __init__(self, user_id: int, email: str, role: str, gym_id: int | None):
        self.user_id = user_id
        self.email = email
        self.role = role
        self.gym_id = gym_id
    
    @property
    def is_super_admin(self) -> bool:
        """Check if user is super admin."""
        return self.role == UserRole.SUPER_ADMIN
    
    @property
    def is_gym_owner(self) -> bool:
        """Check if user is gym owner (admin)."""
        return self.role == UserRole.GYM_OWNER
    
    @property
    def is_staff(self) -> bool:
        """Check if user is staff."""
        return self.role == UserRole.STAFF
    
    @property
    def is_trainer(self) -> bool:
        """Check if user is trainer."""
        return self.role == UserRole.TRAINER
    
    @property
    def is_member(self) -> bool:
        """Check if user is member (deprecated - MEMBER role removed)."""
        return False
    
    @property
    def can_access_all_gyms(self) -> bool:
        """Check if user can access all gyms."""
        return self.is_super_admin
    
    @property
    def can_manage_members(self) -> bool:
        """Check if user can manage members."""
        return self.role in [UserRole.SUPER_ADMIN, UserRole.GYM_OWNER, UserRole.STAFF, UserRole.TRAINER]
    
    @property
    def can_create_members(self) -> bool:
        """Check if user can create members."""
        return self.role in [UserRole.SUPER_ADMIN, UserRole.GYM_OWNER, UserRole.STAFF, UserRole.TRAINER]
    
    @property
    def can_edit_members(self) -> bool:
        """Check if user can edit members."""
        return self.role in [UserRole.SUPER_ADMIN, UserRole.GYM_OWNER, UserRole.STAFF]
    
    @property
    def can_delete_members(self) -> bool:
        """Check if user can delete members."""
        return self.role in [UserRole.SUPER_ADMIN, UserRole.GYM_OWNER]
    
    @property
    def can_manage_payments(self) -> bool:
        """Check if user can manage payments."""
        return self.role in [UserRole.SUPER_ADMIN, UserRole.GYM_OWNER, UserRole.STAFF]
    
    @property
    def can_manage_leads(self) -> bool:
        """Check if user can manage leads."""
        return self.role in [UserRole.SUPER_ADMIN, UserRole.GYM_OWNER, UserRole.STAFF]
    
    @property
    def can_manage_plans(self) -> bool:
        """Check if user can manage plans."""
        return self.role in [UserRole.SUPER_ADMIN, UserRole.GYM_OWNER]
    
    @property
    def can_manage_trainers(self) -> bool:
        """Check if user can manage trainers."""
        return self.role in [UserRole.SUPER_ADMIN, UserRole.GYM_OWNER]


async def get_tenant_context(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TenantContext:
    """Get tenant context from current user.
    
    This dependency extracts gym_id from the JWT token and creates
    a tenant context that enforces data isolation.
    
    If gym_id is not in the token (e.g., user created gym after login),
    it will be looked up from the database.
    
    Usage:
        @router.get("/members")
        async def get_members(tenant: TenantContext = Depends(get_tenant_context)):
            # tenant.gym_id contains the gym_id to filter by
    """
    from app.database.models import User
    
    # Get gym_id from token
    gym_id = current_user.get("gym_id")
    role = current_user.get("role")
    
    # If gym_id is not in token, look it up from database
    if not gym_id and current_user.get("user_id"):
        user_id = int(current_user.get("user_id"))
        user = db.query(User).filter(User.id == user_id).first()
        if user and user.gym_id:
            gym_id = user.gym_id
    
    return TenantContext(
        user_id=int(current_user.get("user_id", 0)),
        email=str(current_user.get("email", "")),
        role=str(role or ""),
        gym_id=gym_id,
    )


def filter_by_gym_id(query, model, gym_id: int | None, allow_all: bool = False):
    """Apply gym_id filter to a query.
    
    Args:
        query: SQLAlchemy query object
        model: SQLAlchemy model class
        gym_id: The gym_id to filter by
        allow_all: If True, SUPER_ADMIN can see all data (currently unused, reserved for future use)
    
    Returns:
        Filtered query
    """
    # Note: allow_all parameter is reserved for future use when implementing SUPER_ADMIN features
    if gym_id is None:
        # No gym_id means SUPER_ADMIN or no restriction
        return query
    
    # Filter by gym_id column
    if hasattr(model, 'gym_id'):
        return query.filter(model.gym_id == gym_id)
    
    return query
