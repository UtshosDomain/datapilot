"""Main FastAPI application"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.core.logging_config import setup_logging
from app.core.middleware import (
    ObservabilityMiddleware,
    RateLimitMiddleware,
)
from app.api.v1 import api_router
from app.database.database import Base, engine

# Structured logging first so everything after it is captured consistently.
setup_logging()

# Create tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="AI-powered Data Analyst Platform",
)

# Middleware order matters: the last one added runs first (outermost).
app.add_middleware(
    RateLimitMiddleware,
    max_requests=settings.AUTH_RATE_LIMIT_MAX_REQUESTS,
    window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
)
# Pure-ASGI and outermost: correlation ids, security headers, access logs,
# and clean JSON 500s on every response path (including errors).
app.add_middleware(ObservabilityMiddleware)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global error handling (clean 500s with correlation IDs).
register_error_handlers(app)

# Include routers
app.include_router(api_router)


@app.get("/")
def root():
    """Root endpoint"""
    return {
        "project": settings.PROJECT_NAME,
        "version": settings.PROJECT_VERSION,
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
