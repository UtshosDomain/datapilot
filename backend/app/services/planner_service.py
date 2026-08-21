"""Phase 6 orchestrator: plan -> execute -> respond -> validate.

The orchestrator is intentionally tolerant. Every LLM-driven stage has a
safe fallback (see ``app/schemas/plan.py::default_plan`` etc.) so a single
LLMParseError, network blip, or unexpected response shape never bubbles up
as a 500 to the user. Each stage's output is persisted onto the ``Analysis``
row, so the API can replay the same plan/validation/response without
re-running the LLM.
"""
from __future__ import annotations

import logging
import math
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import duckdb
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.analysis import Analysis
from app.models.dataset import Dataset, DatasetProfile
from app.schemas.plan import (
    AnalysisPlan,
    PlanStep,
    StructuredResponse,
    ValidationReport,
    default_plan,
)
from app.services.dataset_service import DatasetService
from app.services.llm_service import LLMService
from app.services.visualization_service import VisualizationService

logger = logging.getLogger(__name__)


class PlannerOrchestrator:
    """Coordinates the four Phase 6 agents.

    The methods are written so they can be invoked independently or as part
    of :meth:`run_full_pipeline`. ``run_full_pipeline`` is the entrypoint the
    analysis API uses.
    """

    def __init__(self, llm: Optional[LLMService] = None):
        self.llm = llm

    # ------------------------------------------------------------------
    # Stage 1: Planner
    # ------------------------------------------------------------------

    def make_plan(
        self,
        db: Session,
        dataset_id: str,
        question: str,
        history: Optional[list[dict]] = None,
    ) -> AnalysisPlan:
        """Ask the LLM to decompose the user's question into a plan.

        Falls back to :func:`default_plan` when the LLM is unavailable or
        returns unparseable output.
        """
        schema, profile = self._dataset_context(db, dataset_id)
        try:
            llm = self._get_llm()
            return llm.generate_analysis_plan(
                question=question, schema=schema, profile=profile, history=history
            )
        except Exception as exc:  # noqa: BLE001 - fall back to default plan
            logger.warning("Planner LLM failed, using default plan: %s", exc)
            return default_plan(question)

    # ------------------------------------------------------------------
    # Stage 2: Multi-step execution
    # ------------------------------------------------------------------

    def execute_plan(
        self,
        db: Session,
        analysis: Analysis,
        plan: AnalysisPlan,
    ) -> tuple[str, dict, list[dict]]:
        """Execute every step in the plan.

        For now only ``tool == "sql"`` is actually run (Python sandbox is a
        Phase 4/Phase 6-stretch deliverable; we still record the step so the
        UI can show "skipped" honestly). The first successful step's SQL is
        used as the primary ``sql_query`` for backwards compatibility with the
        result-table UI and report generation.

        Returns ``(primary_sql, primary_result, steps_log)`` where ``steps_log``
        is a list of dicts ready to be serialized as ``StepLogEntry``.
        """
        dataset = db.query(Dataset).filter(Dataset.id == analysis.dataset_id).first()
        if not dataset:
            raise ValueError("Dataset not found")

        file_path = Path(settings.UPLOAD_DIR) / dataset.file_name
        if not file_path.exists():
            raise ValueError("Dataset file not found")
        df = DatasetService.load_dataframe(str(file_path))

        primary_sql = ""
        primary_result: dict = {"columns": [], "rows": []}
        steps_log: list[dict] = []

        steps = plan.analysis_steps or [
            PlanStep(step_number=1, description=plan.interpretation, tool="sql")
        ]

        for step in steps:
            entry: dict[str, Any] = {
                "step_number": step.step_number,
                "description": step.description,
                "tool": step.tool,
                "sql": None,
                "columns": None,
                "row_count": None,
                "error": None,
            }
            if step.tool != "sql":
                entry["error"] = (
                    f"Tool '{step.tool}' not yet executed by orchestrator; "
                    "recorded as planned."
                )
                steps_log.append(entry)
                continue

            sql = (step.sql_template or "").strip() or self._derive_sql_for_step(
                db, analysis, step
            )
            entry["sql"] = sql
            try:
                result = self._run_sql(df, sql)
            except Exception as exc:  # noqa: BLE001 - one bad step shouldn't kill the plan
                logger.warning("Step %s SQL failed: %s", step.step_number, exc)
                entry["error"] = str(exc)
                steps_log.append(entry)
                continue

            entry["columns"] = result["columns"]
            entry["row_count"] = len(result["rows"])
            steps_log.append(entry)

            # First successful step wins as the "primary" result for the legacy
            # single-table UI. Subsequent successful steps are kept in the log
            # only.
            if not primary_sql:
                primary_sql = sql
                primary_result = result

        if not primary_sql:
            # Ensure the analysis still surfaces something so the UI can show
            # an empty table rather than a crash.
            primary_sql = "SELECT 1 AS no_result"

        return primary_sql, primary_result, steps_log

    # ------------------------------------------------------------------
    # Stage 3: Structured response
    # ------------------------------------------------------------------

    def make_response(
        self,
        question: str,
        plan: AnalysisPlan,
        sql: str,
        results: dict,
    ) -> StructuredResponse:
        """Ask the LLM to write a business-friendly summary + findings/recos."""
        try:
            llm = self._get_llm()
            return llm.generate_structured_response(
                question=question, plan=plan, sql=sql, results=results
            )
        except Exception as exc:  # noqa: BLE001 - degrade gracefully
            logger.warning("Response generator failed: %s", exc)
            return _fallback_response(question, results)

    # ------------------------------------------------------------------
    # Stage 4: Validation
    # ------------------------------------------------------------------

    def validate(
        self,
        question: str,
        plan: AnalysisPlan,
        sql: str,
        results: dict,
        draft: StructuredResponse,
    ) -> ValidationReport:
        """Verify the draft response is supported by the data.

        Combines the LLM verdict with deterministic sanity checks so even when
        the LLM is unreachable we still surface a useful confidence score.
        """
        try:
            llm = self._get_llm()
            report = llm.validate_results(
                question=question,
                plan=plan,
                sql=sql,
                results=results,
                draft_response=draft,
            )
        except Exception as exc:  # noqa: BLE001 - deterministic fallback
            logger.warning("Validator LLM failed, using deterministic verdict: %s", exc)
            report = _deterministic_validation(results, draft)

        # Always layer the deterministic checks on top - cheap, robust.
        stat_issues = _stat_sanity_issues(results)
        if stat_issues:
            existing = set(report.concerns)
            for issue in stat_issues:
                if issue not in existing:
                    report.concerns.append(issue)
            if any("nan" in i.lower() or "infinity" in i.lower() for i in stat_issues):
                report.confidence_level = max(0.0, min(report.confidence_level, 0.5))

        if not report.concerns:
            report.validation_status = "valid"
        elif len(report.concerns) <= 2:
            if report.validation_status == "uncertain":
                report.validation_status = "needs_revision"
        return report

    # ------------------------------------------------------------------
    # Pipeline entrypoint
    # ------------------------------------------------------------------

    def run_full_pipeline(
        self,
        db: Session,
        analysis: Analysis,
        history: Optional[list[dict]] = None,
    ) -> Analysis:
        """Plan -> execute -> respond -> validate, persisting every stage."""
        plan = self.make_plan(db, str(analysis.dataset_id), analysis.question, history)
        analysis.plan_json = plan.model_dump()

        primary_sql, primary_result, steps_log = self.execute_plan(db, analysis, plan)
        analysis.sql_query = primary_sql
        analysis.result_json = primary_result
        analysis.status = "completed"
        analysis.updated_at = datetime.utcnow()

        # Visualization (kept identical to the Phase 5 contract).
        try:
            charts = VisualizationService.analyze_and_suggest_charts(
                columns=primary_result.get("columns", []),
                rows=primary_result.get("rows", []),
                question=analysis.question,
            )
            if charts:
                analysis.chart_json = charts[0]
        except Exception as exc:  # noqa: BLE001 - visualization is non-critical
            logger.debug("Visualization generation skipped: %s", exc)

        response = self.make_response(
            question=analysis.question,
            plan=plan,
            sql=primary_sql,
            results=primary_result,
        )
        analysis.summary_text = response.summary
        analysis.findings = list(response.findings)
        analysis.recommendations = list(response.recommendations)

        validation = self.validate(
            question=analysis.question,
            plan=plan,
            sql=primary_sql,
            results=primary_result,
            draft=response,
        )
        analysis.validation_status = validation.validation_status
        analysis.validation_json = validation.model_dump()
        # Append validated step log to the validation JSON so the UI can show it.
        validation_payload = dict(analysis.validation_json or {})
        validation_payload["steps"] = steps_log
        analysis.validation_json = validation_payload

        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_llm(self) -> LLMService:
        if self.llm is None:
            self.llm = LLMService()
        return self.llm

    def _dataset_context(
        self, db: Session, dataset_id: str
    ) -> tuple[str, Optional[dict]]:
        from app.utils.ids import coerce_uuid

        try:
            dataset_uuid = coerce_uuid(dataset_id)
        except ValueError:
            raise ValueError("Dataset not found")
        dataset = db.query(Dataset).filter(Dataset.id == dataset_uuid).first()
        if not dataset:
            raise ValueError("Dataset not found")

        file_path = Path(settings.UPLOAD_DIR) / dataset.file_name
        if not file_path.exists():
            raise ValueError("Dataset file not found")

        df = DatasetService.load_dataframe(str(file_path), use_cache=True)
        schema = "Columns: " + ", ".join(
            f"{col} ({dtype})" for col, dtype in zip(df.columns, df.dtypes)
        )
        profile = (
            db.query(DatasetProfile)
            .filter(DatasetProfile.dataset_id == dataset_uuid)
            .first()
        )
        return schema, profile.profile_json if profile else None

    def _derive_sql_for_step(
        self, db: Session, analysis: Analysis, step: PlanStep
    ) -> str:
        """When a plan step has no ``sql_template``, ask the LLM for one.

        Falls back to a basic ``SELECT * LIMIT 10`` so the pipeline never
        crashes on the first question.
        """
        try:
            llm = self._get_llm()
            schema, profile = self._dataset_context(db, str(analysis.dataset_id))
            return llm.generate_sql_for_question(
                question=step.description or analysis.question,
                schema=schema,
                dataset_name="dataset",
                profile=profile,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Falling back to default SQL for step %s: %s", step.step_number, exc)
            return "SELECT * FROM dataset LIMIT 10"

    @staticmethod
    def _run_sql(df, sql: str) -> dict:
        con = duckdb.connect(database=":memory:")
        try:
            con.register("dataset", df)
            result = con.execute(sql).fetch_df()
        finally:
            con.close()
        return {
            "columns": result.columns.tolist(),
            "rows": result.to_dict(orient="records"),
        }


# ---------------------------------------------------------------------------
# Deterministic fallbacks (used when the LLM is unreachable)
# ---------------------------------------------------------------------------


def _fallback_response(question: str, results: dict) -> StructuredResponse:
    rows = (results or {}).get("rows") or []
    cols = (results or {}).get("columns") or []
    summary = (
        f"Analysis completed for: {question!r}. "
        f"{len(rows)} row(s) returned across {len(cols)} column(s)."
    )
    findings: list[str] = []
    if rows:
        findings.append(f"Returned {len(rows)} row(s) with {len(cols)} column(s).")
        first = rows[0]
        keys = list(first.keys())
        if keys:
            findings.append(f"Sample row keys: {', '.join(keys[:5])}.")
    return StructuredResponse(
        summary=summary,
        findings=findings,
        recommendations=[
            "Re-run with a more specific question for richer findings.",
            "Inspect the SQL tab to verify the generated query.",
        ],
    )


def _stat_sanity_issues(results: dict) -> list[str]:
    """Detect NaN / Infinity / empty-result red flags without calling the LLM."""
    issues: list[str] = []
    rows = (results or {}).get("rows") or []
    if not rows:
        issues.append("Result set is empty.")
    for row in rows[:200]:  # bound the work; we don't need to scan millions
        for key, value in row.items():
            if isinstance(value, float):
                if math.isnan(value):
                    issues.append(f"NaN value in column '{key}'.")
                elif math.isinf(value):
                    issues.append(f"Infinity value in column '{key}'.")
    return issues


def _deterministic_validation(
    results: dict, draft: StructuredResponse
) -> ValidationReport:
    """A non-LLM verdict: pass structural + statistical checks, no claim check."""
    stat_issues = _stat_sanity_issues(results)
    concerns = list(stat_issues)
    if not draft.summary:
        concerns.append("Draft summary was empty.")
    confidence = 0.7 if not concerns else max(0.3, 0.7 - 0.1 * len(concerns))
    status = "valid" if not concerns else "needs_revision"
    return ValidationReport(
        validation_status=status,
        verified_claims=[],
        questionable_claims=[],
        confidence_level=confidence,
        concerns=concerns,
        recommendations=[],
    )
