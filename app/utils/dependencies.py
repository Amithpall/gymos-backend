"""FastAPI dependencies for authentication and authorization."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.utils.security import decode_access_token
from app.schemas.user import UserRole

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Get current authenticated user from JWT token.
    
    This dependency extracts and validates the JWT token from the Authorization header.
    Returns a dictionary with user information from the token payload.
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
# Extract user info from token (JWT standard claim "sub" = subject/user ID)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Return user data as dict - include both "sub" and "user_id" for compatibility
    return {
        "sub": user_id,  # Keep as string from JWT
        "user_id": int(user_id) if isinstance(user_id, str) else user_id,  # Integer for DB queries
        "email": payload.get("email"),
        "role": payload.get("role"),
        "gym_id": payload.get("gym_id"),
    }


async def get_current_active_user(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Get current active user.
    
    Additional check to ensure user is active.
    """
    # The is_active check is done at login time
    # This is a placeholder for additional checks if needed
    return current_user


def require_role(allowed_roles: list[str]):
    """Dependency factory to require specific roles.
    
    Usage:
        @router.get("/admin")
        async def admin_endpoint(user: dict = Depends(require_role([UserRole.GYM_OWNER, UserRole.SUPER_ADMIN]))):
            ...
    """
    async def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user
    
    return role_checker


# Common role dependencies
require_gym_owner = require_role([UserRole.GYM_OWNER, UserRole.SUPER_ADMIN])
require_trainer = require_role([UserRole.TRAINER, UserRole.GYM_OWNER, UserRole.SUPER_ADMIN])
require_super_admin = require_role([UserRole.SUPER_ADMIN])
