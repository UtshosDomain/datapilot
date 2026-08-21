"""API v1 router"""
from fastapi import APIRouter

from app.api.v1 import auth, analysis, conversations, datasets, health, reports

api_router = APIRouter(prefix="/api/v1")

# Include routers
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(datasets.router)
api_router.include_router(analysis.router)
api_router.include_router(conversations.router)
api_router.include_router(reports.router)
