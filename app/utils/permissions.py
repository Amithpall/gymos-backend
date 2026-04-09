"""Permission-based access control system."""
from functools import wraps
from typing import List, Set
from fastapi import HTTPException, status, Depends
from app.schemas.user import UserRole


# Permission definitions
class Permission:
    """Permission constants."""
    # Members
    VIEW_MEMBERS = "view_members"
    CREATE_MEMBERS = "create_members"
    EDIT_MEMBERS = "edit_members"
    DELETE_MEMBERS = "delete_members"
    
    # Payments
    VIEW_PAYMENTS = "view_payments"
    CREATE_PAYMENTS = "create_payments"
    EDIT_PAYMENTS = "edit_payments"
    DELETE_PAYMENTS = "delete_payments"
    
    # Attendance
    VIEW_ATTENDANCE = "view_attendance"
    CREATE_ATTENDANCE = "create_attendance"
    
    # Trainers
    VIEW_TRAINERS = "view_trainers"
    CREATE_TRAINERS = "create_trainers"
    EDIT_TRAINERS = "edit_trainers"
    DELETE_TRAINERS = "delete_trainers"
    
    # Plans
    VIEW_PLANS = "view_plans"
    CREATE_PLANS = "create_plans"
    EDIT_PLANS = "edit_plans"
    DELETE_PLANS = "delete_plans"
    
    # Leads
    VIEW_LEADS = "view_leads"
    CREATE_LEADS = "create_leads"
    EDIT_LEADS = "edit_leads"
    DELETE_LEADS = "delete_leads"
    
    # Gym management
    VIEW_GYM_SETTINGS = "view_gym_settings"
    EDIT_GYM_SETTINGS = "edit_gym_settings"
    VIEW_ALL_GYMS = "view_all_gyms"
    CREATE_GYM = "create_gym"
    
    # Dashboard
    VIEW_DASHBOARD = "view_dashboard"


# Role-based permission mapping
ROLE_PERMISSIONS: dict[str, Set[str]] = {
    # Super Admin - Full access to everything
    UserRole.SUPER_ADMIN: {
        # Members
        Permission.VIEW_MEMBERS,
        Permission.CREATE_MEMBERS,
        Permission.EDIT_MEMBERS,
        Permission.DELETE_MEMBERS,
        # Payments
        Permission.VIEW_PAYMENTS,
        Permission.CREATE_PAYMENTS,
        Permission.EDIT_PAYMENTS,
        Permission.DELETE_PAYMENTS,
        # Attendance
        Permission.VIEW_ATTENDANCE,
        Permission.CREATE_ATTENDANCE,
        # Trainers
        Permission.VIEW_TRAINERS,
        Permission.CREATE_TRAINERS,
        Permission.EDIT_TRAINERS,
        Permission.DELETE_TRAINERS,
        # Plans
        Permission.VIEW_PLANS,
        Permission.CREATE_PLANS,
        Permission.EDIT_PLANS,
        Permission.DELETE_PLANS,
        # Leads
        Permission.VIEW_LEADS,
        Permission.CREATE_LEADS,
        Permission.EDIT_LEADS,
        Permission.DELETE_LEADS,
        # Gym
        Permission.VIEW_GYM_SETTINGS,
        Permission.EDIT_GYM_SETTINGS,
        Permission.VIEW_ALL_GYMS,
        Permission.CREATE_GYM,
        # Dashboard
        Permission.VIEW_DASHBOARD,
    },
    
    # Gym Owner (Admin) - Full access within their gym
    UserRole.GYM_OWNER: {
        # Members
        Permission.VIEW_MEMBERS,
        Permission.CREATE_MEMBERS,
        Permission.EDIT_MEMBERS,
        Permission.DELETE_MEMBERS,
        # Payments
        Permission.VIEW_PAYMENTS,
        Permission.CREATE_PAYMENTS,
        Permission.EDIT_PAYMENTS,
        # Attendance
        Permission.VIEW_ATTENDANCE,
        Permission.CREATE_ATTENDANCE,
        # Trainers
        Permission.VIEW_TRAINERS,
        Permission.CREATE_TRAINERS,
        Permission.EDIT_TRAINERS,
        Permission.DELETE_TRAINERS,
        # Plans
        Permission.VIEW_PLANS,
        Permission.CREATE_PLANS,
        Permission.EDIT_PLANS,
        Permission.DELETE_PLANS,
        # Leads
        Permission.VIEW_LEADS,
        Permission.CREATE_LEADS,
        Permission.EDIT_LEADS,
        Permission.DELETE_LEADS,
        # Gym
        Permission.VIEW_GYM_SETTINGS,
        Permission.EDIT_GYM_SETTINGS,
        # Dashboard
        Permission.VIEW_DASHBOARD,
    },
    
    # Staff - Limited management access
    UserRole.STAFF: {
        # Members
        Permission.VIEW_MEMBERS,
        Permission.CREATE_MEMBERS,
        Permission.EDIT_MEMBERS,
        # Payments
        Permission.VIEW_PAYMENTS,
        Permission.CREATE_PAYMENTS,
        # Attendance
        Permission.VIEW_ATTENDANCE,
        Permission.CREATE_ATTENDANCE,
        # Leads
        Permission.VIEW_LEADS,
        Permission.CREATE_LEADS,
        Permission.EDIT_LEADS,
        # Dashboard
        Permission.VIEW_DASHBOARD,
    },
    
    # Trainer - View and create attendance
    UserRole.TRAINER: {
        # Members
        Permission.VIEW_MEMBERS,
        Permission.CREATE_MEMBERS,
        # Attendance
        Permission.VIEW_ATTENDANCE,
        Permission.CREATE_ATTENDANCE,
        # Dashboard
        Permission.VIEW_DASHBOARD,
    },
}


def has_permission(role: str, permission: str) -> bool:
    """Check if a role has a specific permission.
    
    Args:
        role: The user role
        permission: The permission to check
    
    Returns:
        True if the role has the permission, False otherwise
    """
    if role not in ROLE_PERMISSIONS:
        return False
    return permission in ROLE_PERMISSIONS[role]


def get_role_permissions(role: str) -> Set[str]:
    """Get all permissions for a role.
    
    Args:
        role: The user role
    
    Returns:
        Set of permissions for the role
    """
    return ROLE_PERMISSIONS.get(role, set())


def require_permission(permission: str):
    """Decorator/dependency to require a specific permission.
    
    Usage:
        @router.get("/members")
        @require_permission(Permission.VIEW_MEMBERS)
        async def get_members(...):
            ...
    
    Or as FastAPI dependency:
        @router.get("/members")
        async def get_members(
            user: dict = Depends(require_permission(Permission.VIEW_MEMBERS))
        ):
            ...
    """
    def permission_checker(current_user: dict) -> dict:
        role = current_user.get("role")
        if not role or not has_permission(role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {permission}"
            )
        return current_user
    
    return permission_checker


def require_any_permission(*permissions: str):
    """Dependency to require any of the specified permissions.
    
    Usage:
        @router.get("/members")
        async def get_members(
            user: dict = Depends(require_any_permission(
                Permission.VIEW_MEMBERS,
                Permission.VIEW_DASHBOARD
            ))
        ):
            ...
    """
    def permission_checker(current_user: dict) -> dict:
        role = current_user.get("role")
        if not role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Authentication required"
            )
        
        for perm in permissions:
            if has_permission(role, perm):
                return current_user
        
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"None of the required permissions: {', '.join(permissions)}"
        )
    
    return permission_checker


def require_role_or_higher(required_role: str):
    """Dependency to require a role level or higher.
    
    Args:
        required_role: The minimum role required (user must be this role or higher)
    """
    from app.schemas.user import UserRole
    
    def role_checker(current_user: dict) -> dict:
        role = current_user.get("role")
        if not role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Authentication required"
            )
        
        user_level = UserRole.ROLE_HIERARCHY.get(role, 0)
        required_level = UserRole.ROLE_HIERARCHY.get(required_role, 0)
        
        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{required_role}' or higher required"
            )
        
        return current_user
    
    return role_checker
