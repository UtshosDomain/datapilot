"""Phase 9 tests: cross-cutting API hardening & performance behaviors.

- global exception handler returns a clean JSON 500 with a correlation id
  (tested on a standalone app via the shared ``register_error_handlers``)
- list endpoints respect ``limit``/``offset`` pagination bounds
- the analyses list ships a *slim* payload (≤5 preview rows, no chart spec)
  while the detail endpoint still serves full results
"""
from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.api.v1.analysis import router as analysis_router
from app.core.config import settings
from app.core.errors import register_error_handlers
from app.database.database import get_db
from app.models.analysis import Analysis
from app.models.dataset import Dataset
from app.models.user import User

USER = str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Global error handler
# ---------------------------------------------------------------------------


class TestGlobalErrorHandler:
    @pytest.fixture
    def crashing_app(self):
        application = FastAPI()
        register_error_handlers(application)

        @application.get("/boom")
        def boom():
            raise RuntimeError("secret internal detail: db password=hunter2")

        return application

    def test_unhandled_error_returns_clean_json_500(self, crashing_app):
        client = TestClient(crashing_app, raise_server_exceptions=False)
        resp = client.get("/boom")
        assert resp.status_code == 500
        body = resp.json()
        # No internals leak to the client.
        assert "hunter2" not in resp.text
        assert body["detail"] == "Internal server error. Please try again later."
        assert len(body["request_id"]) == 12

    def test_request_ids_unique_per_request(self, crashing_app):
        client = TestClient(crashing_app, raise_server_exceptions=False)
        first = client.get("/boom").json()["request_id"]
        second = client.get("/boom").json()["request_id"]
        assert first != second


# ---------------------------------------------------------------------------
# Shared fixtures for list-endpoint behavior
# ---------------------------------------------------------------------------


def _make_user(db) -> User:
    row = (
        db.query(User)
        .filter(User.id == uuid.UUID(USER))
        .first()
    )
    if row is None:
        row = User(id=uuid.UUID(USER), email=f"hard-{uuid.uuid4().hex[:8]}@t.co", password_hash="x")
        db.add(row)
        db.commit()
    return row


@pytest.fixture
def seeded(db, tmp_path, monkeypatch):
    """One dataset + 8 completed analyses with oversized result payloads."""
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    user = _make_user(db)

    ds = Dataset(
        user_id=user.id,
        name=f"Seed-{uuid.uuid4().hex[:6]}",
        file_name="seed.csv",
        file_format="csv",
        row_count=10,
        column_count=2,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)

    big_rows = [{"idx": i, "payload": "x" * 500} for i in range(40)]
    rows = []
    for _ in range(8):
        a = Analysis(
            user_id=user.id,
            dataset_id=ds.id,
            question=f"Question {uuid.uuid4().hex[:6]}?",
            status="completed",
            sql_query="SELECT * FROM dataset",
            result_json={"columns": ["idx", "payload"], "rows": big_rows},
            chart_json={"type": "bar", "data": [1] * 200},
        )
        db.add(a)
        rows.append(a)
    db.commit()
    for a in rows:
        db.refresh(a)
    return {"dataset": ds, "analyses": rows}


@pytest.fixture
def api_app(db):
    application = FastAPI()
    application.include_router(analysis_router, prefix="/api/v1")

    def override_db():
        yield db

    application.dependency_overrides[get_db] = override_db
    application.dependency_overrides[get_current_user] = lambda: USER
    return application


@pytest.fixture
def client(api_app):
    return TestClient(api_app)


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------


class TestPagination:
    def test_limit_and_offset(self, client, seeded):
        page1 = client.get("/api/v1/analyses/", params={"limit": 3, "offset": 0})
        page2 = client.get("/api/v1/analyses/", params={"limit": 3, "offset": 3})
        ids1 = [a["id"] for a in page1.json()]
        ids2 = [a["id"] for a in page2.json()]
        assert len(ids1) == 3
        assert len(ids2) == 3
        assert not set(ids1) & set(ids2)

        all_ids = {a["id"] for a in client.get("/api/v1/analyses/").json()}
        assert set(ids1) | set(ids2) <= all_ids

    @pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 999}, {"offset": -1}])
    def test_invalid_paging_rejected_422(self, client, params):
        resp = client.get("/api/v1/analyses/", params=params)
        assert resp.status_code == 422

    def test_newest_first_ordering(self, client, seeded):
        listed = client.get("/api/v1/analyses/").json()
        created = [a["created_at"] for a in listed]
        assert created == sorted(created, reverse=True)


# ---------------------------------------------------------------------------
# Slim list payloads
# ---------------------------------------------------------------------------


class TestSlimListPayloads:
    def test_list_trims_result_rows_and_drops_charts(self, client, seeded):
        listed = client.get("/api/v1/analyses/").json()
        assert listed, "expected at least one analysis"
        for item in listed:
            assert len(item["result_json"]["rows"]) <= 5
            assert item["result_json"]["rows_truncated"] is True
            assert item["chart_json"] is None

    def test_detail_still_returns_full_results(self, client, seeded):
        target = seeded["analyses"][0]
        detail = client.get(f"/api/v1/analyses/{target.id}")
        assert detail.status_code == 200
        body = detail.json()
        assert len(body["result_json"]["rows"]) == 40
        assert body["chart_json"]["type"] == "bar"

    def test_foreign_or_malformed_analysis_404(self, api_app, client, seeded):
        assert client.get(f"/api/v1/analyses/{uuid.uuid4()}").status_code == 404
        assert client.get("/api/v1/analyses/garbage").status_code == 404

        # A different authenticated user must not see USER's analyses.
        api_app.dependency_overrides[get_current_user] = lambda: str(uuid.uuid4())
        foreign = TestClient(api_app)
        target = seeded["analyses"][1]
        assert foreign.get(f"/api/v1/analyses/{target.id}").status_code == 404
