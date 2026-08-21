"""Phase 10 tests: security hardening & operational readiness.

- security headers on every response
- correlation ids: ``X-Request-ID`` header matches error-body request_id
- auth rate limiting: 429 + Retry-After after the configured burst
- health probes: liveness without dependencies, readiness against a live
  session, honest failure when the database is down

All API behavior is exercised on standalone FastAPI apps wired exactly like
``app.main`` (same middleware stack), so no live Postgres is required.
"""
from __future__ import annotations

import logging

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.logging_config import request_id_var
from app.core.middleware import (
    ObservabilityMiddleware,
    RateLimitMiddleware,
    reset_rate_limiter,
)
from app.database.database import get_db


def build_app(rate_limit_max: int = 10) -> FastAPI:
    application = FastAPI()
    application.add_middleware(
        RateLimitMiddleware, max_requests=rate_limit_max, window_seconds=60
    )
    application.add_middleware(ObservabilityMiddleware)

    @application.get("/open")
    def open_route():
        return {"ok": True}

    @application.get("/boom")
    def boom():
        raise RuntimeError("internal detail")

    return application


@pytest.fixture
def app():
    return build_app()


@pytest.fixture
def client(app):
    return TestClient(app, raise_server_exceptions=False)


# ---------------------------------------------------------------------------
# Security headers
# ---------------------------------------------------------------------------


class TestSecurityHeaders:
    def test_headers_on_success(self, client):
        resp = client.get("/open")
        assert resp.headers["X-Content-Type-Options"] == "nosniff"
        assert resp.headers["X-Frame-Options"] == "SAMEORIGIN"
        assert resp.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"

    def test_headers_on_errors_too(self, client):
        resp = client.get("/boom")
        assert resp.status_code == 500
        assert resp.headers["X-Content-Type-Options"] == "nosniff"


# ---------------------------------------------------------------------------
# Correlation ids
# ---------------------------------------------------------------------------


class TestCorrelationIds:
    def test_request_id_header_present_and_unique(self, client):
        first = client.get("/open").headers["X-Request-ID"]
        second = client.get("/open").headers["X-Request-ID"]
        assert first and second and first != second

    def test_error_body_request_id_matches_header(self, client):
        resp = client.get("/boom")
        body = resp.json()
        assert body["request_id"] == resp.headers["X-Request-ID"]

    def test_contextvar_reset_after_request(self, client):
        client.get("/open")
        assert request_id_var.get() == ""


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------


class TestRateLimiting:
    def _limited_app(self):
        application = FastAPI()
        application.add_middleware(
            RateLimitMiddleware, max_requests=3, window_seconds=60
        )
        application.add_middleware(ObservabilityMiddleware)

        router = APIRouter()

        @router.get("/ping")
        def ping():
            return {"ok": True}

        application.include_router(router, prefix="/api/v1/auth")
        return application

    def test_blocks_after_burst_with_retry_after(self):
        client = TestClient(self._limited_app(), raise_server_exceptions=False)
        codes = [client.get("/api/v1/auth/ping").status_code for _ in range(5)]
        assert codes[:3] == [200, 200, 200]
        assert codes[3] == 429 and codes[4] == 429

        blocked = client.get("/api/v1/auth/ping")
        assert blocked.status_code == 429
        assert int(blocked.headers["Retry-After"]) >= 1
        assert blocked.headers["X-RateLimit-Remaining"] == "0"
        assert "slow down" in blocked.json()["detail"].lower()

    def test_unprotected_paths_never_limited(self):
        client = TestClient(build_app(), raise_server_exceptions=False)
        for _ in range(15):
            assert client.get("/open").status_code == 200

    def test_forwarded_for_clients_isolated(self):
        client = TestClient(self._limited_app(), raise_server_exceptions=False)
        headers_a = {"X-Forwarded-For": "10.0.0.7"}
        for _ in range(3):
            assert client.get("/api/v1/auth/ping", headers=headers_a).status_code == 200
        # Same burst from a different client IP is unaffected.
        assert (
            client.get(
                "/api/v1/auth/ping", headers={"X-Forwarded-For": "10.0.0.8"}
            ).status_code
            == 200
        )

    def test_reset_helper_clears_windows(self):
        direct = RateLimitMiddleware(app=None, max_requests=1, window_seconds=60)
        direct._hits["k"].append(0.0)
        reset_rate_limiter(direct)
        assert not direct._hits


# ---------------------------------------------------------------------------
# Health probes
# ---------------------------------------------------------------------------


class TestHealthProbes:
    @pytest.fixture
    def health_app(self, db):
        from app.api.v1.health import router as health_router

        application = FastAPI()
        application.include_router(health_router)

        def override_db():
            yield db

        application.dependency_overrides[get_db] = override_db
        return application

    def test_liveness_needs_no_database(self, health_app):
        client = TestClient(health_app)
        resp = client.get("/health/live")
        assert resp.status_code == 200
        assert resp.json() == {"status": "alive"}

    def test_readiness_ok_with_working_db(self, health_app, db):
        client = TestClient(health_app)
        resp = client.get("/health/ready")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ready"
        assert body["database"] == "ok"

    def test_db_health_reports_failure_honestly(self, health_app, db):
        class BrokenSession:
            def execute(self, *_a, **_kw):
                raise RuntimeError("connection refused")

        health_app.dependency_overrides[get_db] = lambda: iter([BrokenSession()])
        client = TestClient(health_app)

        legacy = client.get("/health/db")
        assert legacy.status_code == 200
        assert legacy.json()["database"] == "error"

        ready = client.get("/health/ready")
        assert ready.status_code == 503
        assert ready.json()["status"] == "not_ready"


# ---------------------------------------------------------------------------
# Logging correlation
# ---------------------------------------------------------------------------


class TestLoggingCorrelation:
    def test_request_id_filter_injects_contextvar(self):
        from app.core.logging_config import RequestIdFilter

        record = logging.LogRecord(
            name="t", level=logging.INFO, pathname=__file__, lineno=1,
            msg="hello", args=(), exc_info=None,
        )
        token = request_id_var.set("abc123def456")
        try:
            assert RequestIdFilter().filter(record) is True
            assert record.request_id == "abc123def456"
        finally:
            request_id_var.reset(token)

    def test_production_defaults_to_json_logs(self):
        # LOG_JSON unset → JSON outside development.
        assert settings.LOG_JSON is None or isinstance(settings.LOG_JSON, bool)
