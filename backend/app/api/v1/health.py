"""Health check API endpoints (Phase 10).

- ``/health/live``  — liveness: is the process up? No dependencies touched,
  so the orchestrator never restarts a healthy-but-busy pod.
- ``/health/ready`` — readiness: can we actually serve traffic? Verifies
  the database round-trips.
- ``/health`` and ``/health/db`` remain for backwards compatibility.
"""
import logging

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check():
    """Health check endpoint (legacy, kept for existing probes)."""
    return {
        "status": "ok",
        "project": settings.PROJECT_NAME,
        "version": settings.PROJECT_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/health/live", status_code=status.HTTP_200_OK)
def liveness():
    """Liveness probe: process is running. Never touches external systems."""
    return {"status": "alive"}


@router.get("/health/db")
def db_health(db: Session = Depends(get_db)):
    """Database connectivity check (legacy path, now with a real query)."""
    return _check_database(db)


@router.get("/health/ready")
def readiness(db: Session = Depends(get_db)):
    """Readiness probe: process + database are both serving."""
    result = _check_database(db)
    if result["database"] != "ok":
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready", **result},
        )
    return {
        "status": "ready",
        "version": settings.PROJECT_VERSION,
        "database": "ok",
    }


def _check_database(db: Session) -> dict:
    try:
        db.execute(text("SELECT 1"))
        return {"database": "ok"}
    except Exception as exc:  # noqa: BLE001 - health must never raise
        logger.warning("Database health check failed: %s", exc)
        return {"database": "error"}
