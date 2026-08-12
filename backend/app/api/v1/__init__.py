"""API v1 router"""
from fastapi import APIRouter

from app.api.v1 import auth, analysis, datasets, health

api_router = APIRouter(prefix="/api/v1")

# Include routers
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(datasets.router)
api_router.include_router(analysis.router)
