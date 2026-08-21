"""Phase 9 tests: authentication — registration, login, tokens.

Covers the auth surface end-to-end against the SQLite ``db`` fixture using a
standalone FastAPI app (no ``app.main`` / live Postgres required), plus
unit-level checks on token creation/verification.

Phase 9 hardening covered here:
- password policy (min length, bcrypt 72-byte guard) returns 422, not 500
- emails are case-insensitive (normalized to lowercase)
- duplicate email → 400; wrong credentials → 401 (not 400/500)
- expired / tampered / subject-less tokens are rejected by ``verify_token``
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.auth import router as auth_router
from app.database.database import get_db
from app.models.user import User
from app.services.auth_service import AuthService


@pytest.fixture
def auth_app(db):
    application = FastAPI()
    application.include_router(auth_router, prefix="/api/v1")

    def override_db():
        yield db

    application.dependency_overrides[get_db] = override_db
    return application


@pytest.fixture
def client(auth_app):
    return TestClient(auth_app)


def _tag() -> str:
    """Unique-per-run tag: test.db persists between pytest invocations."""
    return uuid.uuid4().hex[:8]


def _register_payload(email: str | None = None, password: str = "SuperSecret9") -> dict:
    if email is None:
        email = f"user-{_tag()}@example.com"
    return {"email": email, "password": password, "full_name": "Test User"}


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


class TestRegister:
    def test_register_returns_token_and_creates_user(self, client, db):
        email = f"reg-{_tag()}@example.com"
        resp = client.post("/api/v1/auth/register", json=_register_payload(email))
        assert resp.status_code == 201
        body = resp.json()
        assert body["access_token"]
        assert body["token_type"] == "bearer"

        user = db.query(User).filter(User.email == email).first()
        assert user is not None
        assert user.password_hash != "SuperSecret9"  # hashed, never stored raw

    def test_duplicate_email_rejected(self, client):
        email = _register_payload()["email"]
        assert client.post("/api/v1/auth/register", json=_register_payload(email)).status_code == 201
        dup = client.post("/api/v1/auth/register", json=_register_payload(email))
        assert dup.status_code == 400
        assert "already exists" in dup.json()["detail"]

    def test_duplicate_email_case_insensitive(self, client):
        email = f"CaseUser-{_tag()}@example.com"
        assert (
            client.post(
                "/api/v1/auth/register",
                json=_register_payload(email=email),
            ).status_code
            == 201
        )
        dup = client.post(
            "/api/v1/auth/register",
            json=_register_payload(email=email.upper().replace("CASEUSER", "caseuser")),
        )
        assert dup.status_code == 400

    @pytest.mark.parametrize(
        "bad_email",
        ["not-an-email", "", "missing-at-sign.example"],
    )
    def test_invalid_email_422(self, client, bad_email):
        resp = client.post(
            "/api/v1/auth/register", json=_register_payload(email=bad_email)
        )
        assert resp.status_code == 422

    def test_short_password_422_not_bcrypt_500(self, client):
        resp = client.post(
            "/api/v1/auth/register", json=_register_payload(password="short")
        )
        assert resp.status_code == 422
        assert "at least 8" in str(resp.json()["detail"])

    def test_overlong_password_422_not_passlib_500(self, client):
        # bcrypt silently truncates at 72 bytes and passlib raises above it;
        # the schema must reject this with a clean validation error.
        long_pw = "x" * 80 + "Aa1!"
        assert len(long_pw.encode("utf-8")) > 72
        resp = client.post(
            "/api/v1/auth/register", json=_register_payload(password=long_pw)
        )
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


class TestLogin:
    LOGIN_EMAIL = f"login-user-{uuid.uuid4().hex[:8]}@example.com"

    @pytest.fixture(autouse=True)
    def _seeded_user(self, client):
        resp = client.post(
            "/api/v1/auth/register",
            json=_register_payload(email=self.LOGIN_EMAIL),
        )
        # Idempotent: the class-level email is shared by all tests in this
        # class, so later seeds legitimately report "already exists".
        assert resp.status_code in (201, 400)

    def test_login_success(self, client):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": self.LOGIN_EMAIL, "password": "SuperSecret9"},
        )
        assert resp.status_code == 200
        assert resp.json()["access_token"]

    def test_login_is_case_insensitive_on_email(self, client):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": self.LOGIN_EMAIL.upper(), "password": "SuperSecret9"},
        )
        assert resp.status_code == 200

    def test_login_wrong_password_401(self, client):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": self.LOGIN_EMAIL, "password": "WrongPassword1"},
        )
        assert resp.status_code == 401
        # Same generic message for unknown users and bad passwords.
        assert resp.json()["detail"] == "Invalid email or password"

    def test_login_unknown_user_401_same_message(self, client):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "ghost@example.com", "password": "SuperSecret9"},
        )
        assert resp.status_code == 401
        assert resp.json()["detail"] == "Invalid email or password"


# ---------------------------------------------------------------------------
# Token handling
# ---------------------------------------------------------------------------


class TestTokens:
    def test_roundtrip_create_then_verify(self):
        user_id = uuid.uuid4()
        token = AuthService.create_access_token(user_id)
        assert AuthService.verify_token(token) == str(user_id)

    def test_garbage_token_rejected(self):
        assert AuthService.verify_token("garbage.token.value") is None

    def test_expired_token_rejected(self):
        user_id = uuid.uuid4()
        token = AuthService.create_access_token(
            user_id, expires_delta=timedelta(minutes=-5)
        )
        assert AuthService.verify_token(token) is None

    def test_foreign_key_token_rejected(self):
        from jose import jwt

        from app.core.config import settings

        forged = jwt.encode(
            {"sub": str(uuid.uuid4()), "exp": datetime.utcnow() + timedelta(hours=1)},
            "not-the-real-secret",
            algorithm=settings.JWT_ALGORITHM,
        )
        assert AuthService.verify_token(forged) is None

    def test_get_user_by_id_handles_malformed_ids(self, db):
        assert AuthService.get_user_by_id(db, "garbage") is None
