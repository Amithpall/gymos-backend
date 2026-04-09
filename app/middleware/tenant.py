"""Tenant middleware for multi-tenant gym management."""
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.database.models import Gym


async def get_current_tenant(request: Request) -> Gym:
    """Get the current tenant (gym) from request state."""
    if not hasattr(request.state, "tenant"):
        raise HTTPException(status_code=400, detail="No tenant found in request")
    return request.state.tenant


class TenantMiddleware(BaseHTTPMiddleware):
    """Middleware for gym management - no subdomain routing needed."""

    async def dispatch(self, request: Request, call_next):
        """Process request - simplified for gym management only."""
        # Skip for health checks, docs, and auth endpoints
        if request.url.path in ["/", "/health", "/docs", "/openapi.json", "/redoc"] or request.url.path.startswith("/api/auth/"):
            return await call_next(request)

        # Let the routes handle tenant resolution via authentication
        return await call_next(request)
