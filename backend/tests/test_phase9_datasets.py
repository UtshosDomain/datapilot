"""Phase 9 tests: datasets — validation, storage, profiling, CRUD, API.

Covers the previously untested Phase 2 surface:
- ``validate_file`` extension/size rules
- filename sanitization (path traversal)
- ``load_dataframe`` parse failures raise friendly ValueErrors (not raw
  pandas tracebacks) and the new DataFrame LRU cache behaves correctly
- profiling counts
- service CRUD incl. the fixed ownership bug (``delete_dataset`` compared a
  UUID column against a JWT string and always failed for the real owner)
- standalone-app API coverage: multipart upload, scoped lists, 404s
"""
from __future__ import annotations

import io
import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.api.v1.datasets import router as datasets_router
from app.core.config import settings
from app.database.database import get_db
from app.models.dataset import Dataset
from app.models.user import User
from app.services.dataset_service import (
    DatasetService,
    dataframe_cache_clear,
)

USER_A = str(uuid.uuid4())
USER_B = str(uuid.uuid4())
_RUN = uuid.uuid4().hex[:8]


@pytest.fixture
def users(db):
    def get_or_create(uid: uuid.UUID, email: str) -> User:
        row = db.query(User).filter(User.id == uid).first()
        if row is None:
            row = User(id=uid, email=email, password_hash="x")
            db.add(row)
            db.commit()
        return row

    return (
        get_or_create(uuid.UUID(USER_A), f"a-{_RUN}@ds.test"),
        get_or_create(uuid.UUID(USER_B), f"b-{_RUN}@ds.test"),
    )


# ---------------------------------------------------------------------------
# Validation & filenames
# ---------------------------------------------------------------------------


class TestValidateFile:
    def test_accepts_allowed_extensions(self):
        for name in ("a.csv", "b.XLSX", "c.parquet"):
            DatasetService.validate_file(name, 100)  # must not raise

    @pytest.mark.parametrize(
        ("name", "message"),
        [
            ("noext", "extension"),
            ("archive.zip", "Unsupported file type"),
            ("script.exe", "Unsupported file type"),
        ],
    )
    def test_rejects_bad_extensions(self, name, message):
        with pytest.raises(ValueError, match=message):
            DatasetService.validate_file(name, 100)

    def test_rejects_missing_extension(self):
        with pytest.raises(ValueError, match="extension"):
            DatasetService.validate_file("data", 100)

    def test_rejects_empty_and_oversized(self):
        with pytest.raises(ValueError, match="empty"):
            DatasetService.validate_file("a.csv", 0)
        with pytest.raises(ValueError, match="maximum"):
            DatasetService.validate_file("a.csv", settings.MAX_FILE_SIZE_BYTES + 1)


class TestSafeFilename:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("../../etc/passwd", "passwd"),
            ("my data (final).csv", "my_data_final_.csv"),
            ("C:\\Users\\bob\\report.xlsx", "report.xlsx"),
            ("", "upload"),
        ],
    )
    def test_sanitizes_hostile_names(self, raw, expected):
        assert DatasetService._safe_filename(raw) == expected


# ---------------------------------------------------------------------------
# Loading & caching
# ---------------------------------------------------------------------------


class TestLoadDataframe:
    @pytest.fixture
    def csv_path(self, tmp_path):
        path = tmp_path / "t.csv"
        path.write_text("a,b\n1,x\n2,y\n", encoding="utf-8")
        return str(path)

    def test_roundtrip_csv(self, csv_path):
        df = DatasetService.load_dataframe(csv_path)
        assert list(df.columns) == ["a", "b"]
        assert len(df) == 2

    def test_corrupt_csv_raises_friendly_valueerror(self, tmp_path):
        bad = tmp_path / "bad.csv"
        # Zero bytes: pandas raises EmptyDataError, which must surface as a
        # friendly ValueError rather than a raw pandas exception.
        bad.write_bytes(b"")
        with pytest.raises(ValueError, match="no data"):
            DatasetService.load_dataframe(str(bad))

    def test_unsupported_extension_raises(self, tmp_path):
        f = tmp_path / "weird.tsv"
        f.write_text("a\tb\n", encoding="utf-8")
        with pytest.raises(ValueError, match="Unsupported"):
            DatasetService.load_dataframe(str(f))

    def test_cache_returns_same_object_until_invalidated(self, csv_path):
        dataframe_cache_clear()
        first = DatasetService.load_dataframe(csv_path, use_cache=True)
        second = DatasetService.load_dataframe(csv_path, use_cache=True)
        assert first is second  # served from cache, no re-parse

        dataframe_cache_clear()
        third = DatasetService.load_dataframe(csv_path, use_cache=True)
        assert third is not first

    def test_uncached_loads_are_fresh_objects(self, csv_path):
        dataframe_cache_clear()
        a = DatasetService.load_dataframe(csv_path)
        b = DatasetService.load_dataframe(csv_path)
        assert a is not b


class TestProfile:
    def test_profile_counts(self):
        import pandas as pd

        df = pd.DataFrame(
            {"x": [1, 2, None], "y": ["p", "p", "q"]}
        )
        profile = DatasetService.profile_dataframe(df)
        assert profile["row_count"] == 3
        assert profile["column_count"] == 2
        x_col = next(c for c in profile["columns"] if c["name"] == "x")
        y_col = next(c for c in profile["columns"] if c["name"] == "y")
        assert x_col["null_count"] == 1
        assert y_col["unique_count"] == 2
        assert len(y_col["sample_values"]) == 3


# ---------------------------------------------------------------------------
# Service CRUD (incl. ownership regression)
# ---------------------------------------------------------------------------


class TestDatasetCrud:
    def test_create_get_delete_roundtrip(self, db, users):
        ds = DatasetService.create_dataset_record(
            db=db,
            user_id=USER_A,
            name=f"Roundtrip-{_RUN}",
            description=None,
            file_name=f"{_RUN}_f.csv",
            file_format="csv",
            row_count=5,
            column_count=2,
            profile_json={"row_count": 5, "column_count": 2, "columns": []},
        )
        fetched = DatasetService.get_dataset(db, str(ds.id))
        assert fetched is not None
        assert str(fetched.user_id) == USER_A

        assert DatasetService.delete_dataset(db, str(ds.id), USER_A) is True
        assert DatasetService.get_dataset(db, str(ds.id)) is None

    def test_foreign_user_cannot_delete(self, db, users):
        """Regression: this used to compare UUID != str and always fail."""
        ds = DatasetService.create_dataset_record(
            db=db,
            user_id=USER_A,
            name=f"Guarded-{_RUN}",
            description=None,
            file_name=f"{_RUN}_g.csv",
            file_format="csv",
            row_count=1,
            column_count=1,
            profile_json={"columns": []},
        )
        assert DatasetService.delete_dataset(db, str(ds.id), USER_B) is False
        assert DatasetService.get_dataset(db, str(ds.id)) is not None
        # Cleanup so repeated runs stay tidy.
        DatasetService.delete_dataset(db, str(ds.id), USER_A)

    def test_malformed_ids_return_none_false(self, db, users):
        assert DatasetService.get_dataset(db, "garbage") is None
        assert DatasetService.delete_dataset(db, "garbage", USER_A) is False
        assert DatasetService.get_profile(db, "garbage") is None

    def test_list_scoped_to_owner(self, db, users):
        mine = DatasetService.create_dataset_record(
            db=db,
            user_id=USER_A,
            name=f"Scoped-{_RUN}",
            description=None,
            file_name=f"{_RUN}_s.csv",
            file_format="csv",
            row_count=1,
            column_count=1,
            profile_json={"columns": []},
        )
        rows = DatasetService.list_datasets(db, USER_A)
        assert mine.id in {d.id for d in rows}
        DatasetService.delete_dataset(db, str(mine.id), USER_A)


# ---------------------------------------------------------------------------
# API layer (standalone app)
# ---------------------------------------------------------------------------


@pytest.fixture
def api_app(db):
    application = FastAPI()
    application.include_router(datasets_router, prefix="/api/v1")

    def override_db():
        yield db

    application.dependency_overrides[get_db] = override_db
    application.dependency_overrides[get_current_user] = lambda: USER_A
    return application


@pytest.fixture
def client(api_app):
    return TestClient(api_app)


CSV_BYTES = b"a,b\n1,x\n2,y\n3,z\n"


class TestDatasetsAPI:
    def test_upload_list_get_profile_roundtrip(self, client):
        resp = client.post(
            "/api/v1/datasets/upload",
            data={
                "name": f"Upload-{_RUN}",
                "description": "phase9 api test",
            },
            files={"file": ("numbers.csv", io.BytesIO(CSV_BYTES), "text/csv")},
        )
        assert resp.status_code == 201
        body = resp.json()
        ds_id = body["id"]
        assert body["row_count"] == 3
        assert body["file_format"] == "csv"

        listed = client.get("/api/v1/datasets/")
        assert listed.status_code == 200
        assert any(d["id"] == ds_id for d in listed.json()["datasets"])

        got = client.get(f"/api/v1/datasets/{ds_id}")
        assert got.status_code == 200

        profile = client.get(f"/api/v1/datasets/{ds_id}/profile")
        assert profile.status_code == 200
        assert profile.json()["profile_json"]["row_count"] == 3

        # Cleanup stored file + row.
        assert client.delete(f"/api/v1/datasets/{ds_id}").status_code == 204

    def test_upload_rejects_disallowed_extension(self, client):
        resp = client.post(
            "/api/v1/datasets/upload",
            data={"name": "Bad"},
            files={"file": ("evil.exe", io.BytesIO(b"MZ..."), "application/octet-stream")},
        )
        assert resp.status_code == 400
        assert "Unsupported file type" in resp.json()["detail"]

    def test_get_unknown_and_malformed_ids_404(self, client):
        assert client.get(f"/api/v1/datasets/{uuid.uuid4()}").status_code == 404
        assert client.get("/api/v1/datasets/garbage").status_code == 404
        assert client.get("/api/v1/datasets/garbage/profile").status_code == 404

    def test_foreign_user_cannot_see_or_delete(self, api_app, db, users):
        ds = DatasetService.create_dataset_record(
            db=db,
            user_id=USER_A,
            name=f"Private-{_RUN}",
            description=None,
            file_name=f"{_RUN}_p.csv",
            file_format="csv",
            row_count=1,
            column_count=1,
            profile_json={"columns": []},
        )
        api_app.dependency_overrides[get_current_user] = lambda: USER_B
        client_b = TestClient(api_app)

        assert client_b.get(f"/api/v1/datasets/{ds.id}").status_code == 404
        assert client_b.delete(f"/api/v1/datasets/{ds.id}").status_code == 404

        DatasetService.delete_dataset(db, str(ds.id), USER_A)

    def test_pagination_respected(self, client):
        created = []
        try:
            for i in range(3):
                r = client.post(
                    "/api/v1/datasets/upload",
                    data={"name": f"Paged-{_RUN}-{i}"},
                    files={"file": ("p.csv", io.BytesIO(CSV_BYTES), "text/csv")},
                )
                assert r.status_code == 201
                created.append(r.json()["id"])

            page = client.get("/api/v1/datasets/", params={"limit": 2})
            ids = [d["id"] for d in page.json()["datasets"]]
            mine_pages = [i for i in ids if i in created]
            assert len(mine_pages) == 2  # limit honored
            # Newest-first: the two most recent of *our* uploads fill the page.
            assert mine_pages == [created[-1], created[1]]
        finally:
            for ds_id in created:
                client.delete(f"/api/v1/datasets/{ds_id}")
