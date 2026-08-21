"""Phase 9 tests: the Phase 6 analysis pipeline orchestrator.

The orchestrator was only exercised indirectly (through conversation tests
that monkeypatched the whole pipeline). These tests drive each stage with a
controllable fake LLM so we can verify:

- planner success and fallback (``default_plan``) on LLM failure
- multi-step execution: SQL runs, non-SQL steps are recorded as skipped,
  total failure degrades to a placeholder query instead of crashing
- end-to-end ``run_full_pipeline`` happy path persists every stage output
- total LLM outage still yields completed analyses via deterministic
  fallbacks (the core Phase 6 reliability promise)
- NaN/Infinity sanity checks cap validator confidence

No network access, no API keys required.
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.analysis import Analysis
from app.models.dataset import Dataset
from app.models.user import User
from app.schemas.plan import (
    AnalysisPlan,
    PlanStep,
    StructuredResponse,
    ValidationReport,
    default_plan,
)
from app.services.planner_service import PlannerOrchestrator, _stat_sanity_issues

_RUN = uuid.uuid4().hex[:8]

CSV_CONTENT = "region,amount\nNorth,1200\nSouth,950\nEast,1100\n"


class FakeLLM:
    """Scriptable stand-in for LLMService; every method is overridable."""

    def __init__(self):
        self.fail = False
        self.plan = AnalysisPlan(
            interpretation="Total amount per region",
            primary_tool="sql",
            analysis_steps=[
                PlanStep(
                    step_number=1,
                    description="Sum amount grouped by region",
                    tool="sql",
                    sql_template="SELECT region, SUM(amount) AS total FROM dataset GROUP BY region ORDER BY total DESC",
                )
            ],
        )
        self.response = StructuredResponse(
            summary="North leads regional totals.",
            findings=["North has the highest total."],
            recommendations=["Review South region performance."],
        )
        self.validation = ValidationReport(
            validation_status="valid",
            verified_claims=["Totals match source data"],
            questionable_claims=[],
            confidence_level=0.9,
            concerns=[],
            recommendations=[],
        )

    def _maybe_fail(self):
        if self.fail:
            raise RuntimeError("LLM unavailable")

    def generate_analysis_plan(self, **kwargs) -> AnalysisPlan:
        self._maybe_fail()
        return self.plan

    def generate_sql_for_question(self, **kwargs) -> str:
        self._maybe_fail()
        return "SELECT * FROM dataset LIMIT 10"

    def generate_structured_response(self, **kwargs) -> StructuredResponse:
        self._maybe_fail()
        return self.response

    def validate_results(self, **kwargs) -> ValidationReport:
        self._maybe_fail()
        return self.validation


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def uploaded_dataset(db, tmp_path, monkeypatch):
    """A user + dataset whose CSV lives in a temp UPLOAD_DIR."""
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    file_path = tmp_path / f"{_RUN}_regions.csv"
    file_path.write_text(CSV_CONTENT, encoding="utf-8")

    # Fresh user per fixture invocation: test.db persists between runs AND
    # this fixture runs once per test within a run.
    uid = uuid.uuid4()
    db.add(User(id=uid, email=f"pipe-{uuid.uuid4().hex[:8]}@t.co", password_hash="x"))
    db.commit()
    ds = Dataset(
        user_id=uid,
        name=f"Regions-{uuid.uuid4().hex[:8]}",
        file_name=file_path.name,
        file_format="csv",
        row_count=3,
        column_count=2,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


@pytest.fixture
def analysis(db, uploaded_dataset):
    row = Analysis(
        user_id=uploaded_dataset.user_id,
        dataset_id=uploaded_dataset.id,
        question="What are totals by region?",
        status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@pytest.fixture
def fake_llm():
    return FakeLLM()


@pytest.fixture
def orchestrator(fake_llm):
    return PlannerOrchestrator(llm=fake_llm)


# ---------------------------------------------------------------------------
# Stage tests
# ---------------------------------------------------------------------------


class TestMakePlan:
    def test_returns_llm_plan(self, orchestrator, db, uploaded_dataset, fake_llm):
        plan = orchestrator.make_plan(db, str(uploaded_dataset.id), "totals?")
        assert plan.interpretation == "Total amount per region"
        assert plan.analysis_steps[0].sql_template.startswith("SELECT region")

    def test_falls_back_to_default_plan_on_llm_failure(
        self, orchestrator, db, uploaded_dataset, fake_llm
    ):
        fake_llm.fail = True
        plan = orchestrator.make_plan(db, str(uploaded_dataset.id), "totals?")
        assert isinstance(plan, AnalysisPlan)
        assert plan.interpretation  # default_plan always fills this

    def test_unknown_dataset_raises_value_error(self, orchestrator, db):
        with pytest.raises(ValueError):
            orchestrator.make_plan(db, str(uuid.uuid4()), "q?")


class TestExecutePlan:
    def test_sql_step_produces_primary_result(self, orchestrator, db, analysis):
        plan = default_plan(analysis.question)
        plan.analysis_steps = [
            PlanStep(
                step_number=1,
                description="sum by region",
                tool="sql",
                sql_template="SELECT region, SUM(amount) AS total FROM dataset GROUP BY region",
            )
        ]
        primary_sql, result, log = orchestrator.execute_plan(db, analysis, plan)
        assert primary_sql.startswith("SELECT region")
        assert result["columns"] == ["region", "total"]
        assert len(result["rows"]) == 3
        assert log[0]["error"] is None
        assert log[0]["row_count"] == 3

    def test_non_sql_steps_recorded_not_executed(self, orchestrator, db, analysis):
        plan = default_plan(analysis.question)
        plan.analysis_steps = [
            PlanStep(step_number=1, description="plot it", tool="python")
        ]
        _, _, log = orchestrator.execute_plan(db, analysis, plan)
        assert log[0]["tool"] == "python"
        assert "not yet executed" in log[0]["error"]

    def test_all_steps_failing_degrades_to_placeholder(self, orchestrator, db, analysis):
        plan = default_plan(analysis.question)
        plan.analysis_steps = [
            PlanStep(
                step_number=1,
                description="broken",
                tool="sql",
                sql_template="SELECT nonexistent_col FROM dataset",
            )
        ]
        primary_sql, result, log = orchestrator.execute_plan(db, analysis, plan)
        assert primary_sql == "SELECT 1 AS no_result"
        assert result["rows"] == []
        assert log[0]["error"]  # failure recorded, not swallowed


# ---------------------------------------------------------------------------
# Full pipeline
# ---------------------------------------------------------------------------


class TestFullPipeline:
    def test_happy_path_persists_every_stage(
        self, orchestrator, db, analysis, fake_llm
    ):
        result = orchestrator.run_full_pipeline(db, analysis)
        db.refresh(result)

        assert result.status == "completed"
        assert result.sql_query.startswith("SELECT region")
        assert len(result.result_json["rows"]) == 3
        assert result.summary_text == "North leads regional totals."
        assert result.findings == ["North has the highest total."]
        assert result.recommendations == ["Review South region performance."]
        assert result.validation_status == "valid"
        # Step log appended into validation_json for the UI.
        assert result.validation_json["steps"][0]["row_count"] == 3
        assert result.plan_json["interpretation"] == "Total amount per region"

    def test_total_llm_outage_still_completes(
        self, orchestrator, db, analysis, fake_llm
    ):
        fake_llm.fail = True
        result = orchestrator.run_full_pipeline(db, analysis)

        # The pipeline's core promise: no crash, usable degraded output.
        assert result.status == "completed"
        assert "completed" in result.summary_text.lower()
        assert result.validation_status in {"valid", "needs_revision", "uncertain"}

    def test_missing_dataset_file_marks_step_error(
        self, orchestrator, db, analysis, tmp_path
    ):
        # Remove the backing file after creation.
        (tmp_path / f"{_RUN}_regions.csv").unlink()
        with pytest.raises(ValueError):
            orchestrator.run_full_pipeline(db, analysis)


# ---------------------------------------------------------------------------
# Deterministic validation checks
# ---------------------------------------------------------------------------


class TestStatSanity:
    def test_detects_nan_and_infinity(self):
        results = {
            "columns": ["a", "b"],
            "rows": [{"a": float("nan"), "b": float("inf")}],
        }
        issues = _stat_sanity_issues(results)
        assert any("NaN" in i for i in issues)
        assert any("Infinity" in i for i in issues)

    def test_empty_result_flagged(self):
        assert _stat_sanity_issues({"columns": [], "rows": []}) == [
            "Result set is empty."
        ]

    def test_validator_caps_confidence_on_stat_issues(
        self, orchestrator, fake_llm
    ):
        fake_llm.validation.confidence_level = 0.95
        bad_results = {
            "columns": ["a"],
            "rows": [{"a": float("nan")}],
        }
        draft = StructuredResponse(summary="s", findings=[], recommendations=[])
        report = orchestrator.validate(
            question="q?", plan=default_plan("q?"), sql="SELECT 1", results=bad_results,
            draft=draft,
        )
        assert report.confidence_level <= 0.5
        assert any("NaN" in c for c in report.concerns)

    def test_clean_results_stay_valid(self, orchestrator, fake_llm):
        good_results = {"columns": ["a"], "rows": [{"a": 1}]}
        draft = StructuredResponse(summary="s", findings=[], recommendations=[])
        report = orchestrator.validate(
            question="q?", plan=default_plan("q?"), sql="SELECT 1", results=good_results,
            draft=draft,
        )
        assert report.validation_status == "valid"
