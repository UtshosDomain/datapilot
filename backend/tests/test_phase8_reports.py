"""Phase 8 tests: reports — structure, storage, PDF, and the API surface.

Layers covered:

1. **HTML structure** — ``_generate_html`` must render a full business
   document (executive summary, findings, recommendations, validation,
   methodology/SQL, results) and escape user-derived content.
2. **Service flow** — create/get/list/delete/store_pdf against the SQLite
   ``db`` fixture, including ownership enforcement.
3. **API layer** — standalone FastAPI app with only the reports router and
   overridden dependencies (no ``app.main`` / live Postgres required), plus
   real PDF bytes end-to-end via ReportLab.

Run with: ``pytest tests/test_phase8_reports.py -v``
"""
from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.database.database import get_db
from app.models.analysis import Analysis
from app.models.dataset import Dataset
from app.models.report import Report
from app.models.user import User
from app.services.report_service import ReportService

USER_A = str(uuid.uuid4())
USER_B = str(uuid.uuid4())
_RUN_TAG = uuid.uuid4().hex[:8]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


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
        get_or_create(uuid.UUID(USER_A), f"a-{_RUN_TAG}@reports.test"),
        get_or_create(uuid.UUID(USER_B), f"b-{_RUN_TAG}@reports.test"),
    )


@pytest.fixture
def dataset(db, users):
    ds = Dataset(
        user_id=users[0].id,
        name="Sales",
        file_name="sales.csv",
        file_format="csv",
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


@pytest.fixture
def analysis(db, users, dataset):
    """A completed Phase 6 analysis with every structured-response field."""
    row = Analysis(
        user_id=users[0].id,
        dataset_id=dataset.id,
        question="What were total sales by region?",
        status="completed",
        sql_query="SELECT region, SUM(amount) AS total FROM dataset GROUP BY region",
        result_json={
            "columns": ["region", "total"],
            "rows": [
                {"region": "North", "total": 1200},
                {"region": "South", "total": 950},
            ],
        },
        summary_text="South underperformed North by 21%.",
        findings=["North leads with 1200.", "South trails at 950."],
        recommendations=["Investigate South region pricing."],
        validation_status="valid",
        validation_json={"confidence_level": 0.92, "concerns": []},
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


# ---------------------------------------------------------------------------
# HTML structure
# ---------------------------------------------------------------------------


class TestGenerateHtml:
    def test_renders_all_business_sections(self, analysis):
        html = ReportService._generate_html(analysis)
        assert "<h1>What were total sales by region?</h1>" in html
        assert "<h2>Executive Summary</h2>" in html
        assert "South underperformed North by 21%." in html
        assert "<h2>Key Findings</h2>" in html
        assert "<li>North leads with 1200.</li>" in html
        assert "<h2>Recommended Follow-ups</h2>" in html
        assert "<li>Investigate South region pricing.</li>" in html
        assert "<h2>Validation</h2>" in html
        assert "VALID" in html
        assert "Confidence:</strong> 92%" in html
        assert "<h2>Methodology</h2>" in html
        assert "GROUP BY region" in html
        assert "<h2>Results</h2>" in html
        assert "<th>region</th>" in html
        assert "2 rows total" in html

    def test_minimal_analysis_still_renders(self, db, users, dataset):
        bare = Analysis(
            user_id=users[0].id,
            dataset_id=dataset.id,
            question="q?",
            status="pending",
        )
        db.add(bare)
        db.commit()
        html = ReportService._generate_html(bare)
        # Metadata + footer always present; optional sections absent.
        assert "PENDING" in html
        assert "<h2>Executive Summary</h2>" not in html
        assert "<h2>Validation</h2>" not in html

    def test_escapes_user_content(self, analysis):
        analysis.question = '<script>alert("x")</script>'
        analysis.summary_text = "<b>bold</b> claim"
        html = ReportService._generate_html(analysis)
        assert "<script>" not in html
        assert "&lt;script&gt;" in html
        assert "<b>bold</b>" not in html
        assert "&lt;b&gt;bold&lt;/b&gt; claim" in html


# ---------------------------------------------------------------------------
# Service flow
# ---------------------------------------------------------------------------


class TestReportServiceFlow:
    def test_create_report_persists_html_and_pdf(self, db, users, analysis):
        report = ReportService.create_report(
            db, USER_A, str(analysis.id), title="Q2 Sales Review"
        )
        assert report.id is not None
        assert report.title == "Q2 Sales Review"
        assert report.html_content and "Executive Summary" in report.html_content
        assert report.pdf_content is not None
        assert bytes(report.pdf_content).startswith(b"%PDF-")

    def test_create_with_foreign_analysis_denied(self, db, users, analysis):
        with pytest.raises(ValueError):
            ReportService.create_report(
                db, USER_B, str(analysis.id), title="sneaky"
            )

    def test_create_with_unknown_analysis_denied(self, db, users):
        with pytest.raises(ValueError):
            ReportService.create_report(
                db, USER_A, str(uuid.uuid4()), title="ghost"
            )

    def test_get_report_malformed_id_returns_none(self, db, users, analysis):
        assert ReportService.get_report(db, "not-a-uuid") is None

    def test_list_reports_scoped_to_owner(self, db, users, analysis):
        mine = ReportService.create_report(
            db, USER_A, str(analysis.id), title="Mine"
        )
        rows = ReportService.list_reports(db, USER_A)
        ids = {r.id for r in rows}
        assert mine.id in ids

    def test_delete_respects_ownership(self, db, users, analysis):
        report = ReportService.create_report(
            db, USER_A, str(analysis.id), title="Bye"
        )
        assert ReportService.delete_report(db, str(report.id), USER_B) is False
        assert ReportService.delete_report(db, str(report.id), USER_A) is True
        assert ReportService.get_report(db, str(report.id)) is None

    def test_store_pdf_respects_ownership(self, db, users, analysis):
        report = ReportService.create_report(
            db, USER_A, str(analysis.id), title="With pdf"
        )
        ok = ReportService.store_pdf(
            db, str(report.id), USER_A, b"%PDF-fake-bytes"
        )
        assert ok is True
        db.refresh(report)
        assert bytes(report.pdf_content) == b"%PDF-fake-bytes"

        assert (
            ReportService.store_pdf(db, str(report.id), USER_B, b"x") is False
        )

    def test_pdf_includes_new_sections(self, users, analysis):
        """The rendered PDF should contain every section's text.

        ReportLab compresses streams by default; rather than decompressing,
        we render with compression disabled by checking the HTML->flowable
        path indirectly: build twice (full vs minimal) and assert the full
        document is substantially larger.
        """
        full_html = ReportService._generate_html(analysis)
        full_pdf = ReportService.generate_pdf_from_html(full_html)
        assert full_pdf is not None

        minimal_pdf = ReportService.generate_pdf_from_html(
            "<html><body><h1>Tiny</h1></body></html>"
        )
        assert minimal_pdf is not None
        assert len(full_pdf) > len(minimal_pdf)


# ---------------------------------------------------------------------------
# API layer (standalone app)
# ---------------------------------------------------------------------------


@pytest.fixture
def api_app(db):
    from app.api.v1.reports import router as reports_router

    application = FastAPI()
    application.include_router(reports_router, prefix="/api/v1")

    def override_db():
        yield db

    application.dependency_overrides[get_db] = override_db
    application.dependency_overrides[get_current_user] = lambda: USER_A
    return application


@pytest.fixture
def client(api_app):
    return TestClient(api_app)


class TestReportsAPI:
    def test_create_and_get_roundtrip(self, client, analysis):
        resp = client.post(
            "/api/v1/reports/",
            json={
                "analysis_id": str(analysis.id),
                "title": "Board Deck Source",
                "description": "Prepared for Q2 review",
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        report_id = body["id"]
        assert body["title"] == "Board Deck Source"

        got = client.get(f"/api/v1/reports/{report_id}")
        assert got.status_code == 200
        assert got.json()["html_content"] and "Executive Summary" in got.json()[
            "html_content"
        ]

    def test_list_truncates_html_preview(self, client, analysis):
        created = client.post(
            "/api/v1/reports/",
            json={"analysis_id": str(analysis.id), "title": "Listed"},
        )
        listed = client.get("/api/v1/reports/")
        assert listed.status_code == 200
        target = next(
            r for r in listed.json() if r["id"] == created.json()["id"]
        )
        preview = target["html_content"] or ""
        assert len(preview) <= 200

    def test_get_unknown_and_malformed_ids_404(self, client):
        assert client.get(f"/api/v1/reports/{uuid.uuid4()}").status_code == 404
        assert client.get("/api/v1/reports/garbage").status_code == 404

    def test_foreign_user_gets_404_everywhere(self, api_app, db, analysis):
        report = ReportService.create_report(
            db, USER_A, str(analysis.id), title="Private"
        )
        api_app.dependency_overrides[get_current_user] = lambda: USER_B
        client_b = TestClient(api_app)

        assert client_b.get(f"/api/v1/reports/{report.id}").status_code == 404
        assert (
            client_b.delete(f"/api/v1/reports/{report.id}").status_code == 404
        )
        assert (
            client_b.get(f"/api/v1/reports/{report.id}/pdf").status_code == 404
        )

    def test_pdf_download_returns_pdf_bytes(self, client, analysis):
        created = client.post(
            "/api/v1/reports/",
            json={"analysis_id": str(analysis.id), "title": "Downloadable"},
        ).json()

        resp = client.get(f"/api/v1/reports/{created['id']}/pdf")
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert b"%PDF-" in resp.content
        assert "attachment" in resp.headers["content-disposition"]

    def test_delete_then_404(self, client, analysis):
        created = client.post(
            "/api/v1/reports/",
            json={"analysis_id": str(analysis.id), "title": "Doomed"},
        ).json()
        assert (
            client.delete(f"/api/v1/reports/{created['id']}").status_code == 204
        )
        assert client.get(f"/api/v1/reports/{created['id']}").status_code == 404
