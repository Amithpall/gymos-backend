"""FastAPI application entry point."""
import time
from collections import defaultdict
from threading import Lock
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.config import get_settings
from app.database.db import init_db
from app.routes import auth, members, trainers, plans, payments, attendance, leads, gyms
from app.routes.dashboard import router as dashboard_router
from app.routes.invite import router as invite_router
from app.routes.diet import router as diet_router
from app.routes.progress import router as progress_router
from app.routes.admin import router as admin_router
from app.routes.subscription import router as subscription_router
from app.routes.staff_requests import router as staff_requests_router
from app.routes.notifications import router as notifications_router
from app.routes.gym_subscriptions import router as gym_subscriptions_router
from app.middleware.tenant import TenantMiddleware
from app.middleware.errors import register_error_handlers
from app.utils.logging import logger

settings = get_settings()


# Rate limiting middleware
class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory rate limiting middleware."""
    
    def __init__(self, app: ASGIApp, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests = defaultdict(list)
        self.lock = Lock()
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks and docs
        if request.url.path in ["/", "/health", "/docs", "/openapi.json", "/redoc"]:
            return await call_next(request)
        
        client_ip = request.client.host if request.client else "unknown"
        
        with self.lock:
            now = time.time()
            # Clean old requests (older than 1 minute)
            self.requests[client_ip] = [
                req_time for req_time in self.requests[client_ip]
                if now - req_time < 60
            ]
            
            # Check rate limit
            if len(self.requests[client_ip]) >= self.requests_per_minute:
                logger.warning(f"Rate limit exceeded for {client_ip}")
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Too many requests. Please try again later."}
                )
            
            # Add current request
            self.requests[client_ip].append(now)
        
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit-requests_per_min"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(
            self.requests_per_minute - len(self.requests[client_ip])
        )
        
        return response


# Request logging middleware
class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log all requests with timing."""
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        response = await call_next(request)
        
        duration_ms = (time.time() - start_time) * 1000
        logger.info(
            f"{request.method} {request.url.path} - {response.status_code} - {duration_ms:.2f}ms"
        )
        
        response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
        
        return response


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="GymOS - Gym Management + Marketing SaaS Platform",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limiting (disabled for development)
# app.add_middleware(RateLimitMiddleware, requests_per_minute=120)

# Add request logging
app.add_middleware(RequestLoggingMiddleware)

# Add tenant middleware
app.add_middleware(TenantMiddleware)

# Register error handlers
register_error_handlers(app)


# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(members.router, prefix="/api")
app.include_router(trainers.router, prefix="/api")
app.include_router(plans.router, prefix="/api")
app.include_router(payments.router, prefix="/api")
app.include_router(attendance.router, prefix="/api")
app.include_router(leads.router, prefix="/api")
app.include_router(gyms.router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")

app.include_router(invite_router, prefix="/api")
app.include_router(diet_router, prefix="/api")
app.include_router(progress_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(subscription_router, prefix="/api")
app.include_router(staff_requests_router, prefix="/api")
app.include_router(notifications_router, prefix="/api")
app.include_router(gym_subscriptions_router, prefix="/api")


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    logger.info("Starting GymOS API...")
    init_db()
    logger.info("Database initialized successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down GymOS API...")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Welcome to GymOS API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/test-db")
async def test_database():
    """Test database connectivity."""
    from sqlalchemy import text
    from app.database.db import SessionLocal
    
    try:
        db = SessionLocal()
        # Test connection with a simple query
        result = db.execute(text("SELECT 1"))
        db.close()
        return {
            "status": "success",
            "message": "Database connection successful",
            "database": "PostgreSQL"
        }
    except Exception as e:
        logger.error(f"Database connection failed: {str(e)}")
        return {
            "status": "error",
            "message": str(e),
            "database": "PostgreSQL"
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
