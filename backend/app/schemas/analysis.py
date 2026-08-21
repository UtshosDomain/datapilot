"""Analysis request and response schemas"""
from typing import Any, Optional

from pydantic import BaseModel


class CreateAnalysisRequest(BaseModel):
    dataset_id: str
    question: str
    # Phase 7: optional conversation thread. When provided, the planner is
    # primed with the most recent N turns from this conversation and the
    # user + assistant turns are appended back to it.
    conversation_id: str | None = None


class StepLogEntry(BaseModel):
    """One step in a multi-step analysis execution."""

    step_number: int
    description: str
    tool: str  # "sql" | "python"
    sql: Optional[str] = None
    columns: Optional[list[str]] = None
    row_count: Optional[int] = None
    error: Optional[str] = None


class PlanSummary(BaseModel):
    """Compact view of an AnalysisPlan for API consumers."""

    interpretation: str
    primary_tool: str
    expected_output_type: str
    visualization_suggested: bool
    complexity_score: float
    step_count: int


class ValidationSummary(BaseModel):
    """Compact view of a ValidationReport for API consumers."""

    validation_status: str
    confidence_level: float
    verified_claims: list[str] = []
    questionable_claims: list[str] = []
    concerns: list[str] = []
    recommendations: list[str] = []


class AnalysisResponse(BaseModel):
    id: str
    dataset_id: str
    question: str
    status: str
    sql_query: Optional[str] = None
    result_json: Optional[dict] = None
    chart_json: Optional[dict] = None
    # Phase 6: planner output, validator verdict, structured response.
    plan: Optional[PlanSummary] = None
    validation: Optional[ValidationSummary] = None
    summary_text: Optional[str] = None
    findings: list[str] = []
    recommendations: list[str] = []
    steps: list[StepLogEntry] = []
    created_at: str
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True
        # Allow ORM models with extra attributes (None) to populate defaults.
        arbitrary_types_allowed = True


def build_plan_summary(plan_json: Optional[dict[str, Any]]) -> Optional[PlanSummary]:
    """Reduce a stored plan_json dict to a PlanSummary for the API."""
    if not plan_json:
        return None
    steps = plan_json.get("analysis_steps") or []
    return PlanSummary(
        interpretation=plan_json.get("interpretation", ""),
        primary_tool=plan_json.get("primary_tool", "sql"),
        expected_output_type=plan_json.get("expected_output_type", "table"),
        visualization_suggested=bool(plan_json.get("visualization_suggested", True)),
        complexity_score=float(plan_json.get("complexity_score", 0.5)),
        step_count=len(steps),
    )


def build_validation_summary(
    validation_status: Optional[str],
    validation_json: Optional[dict[str, Any]],
) -> Optional[ValidationSummary]:
    """Reduce stored validation columns to a ValidationSummary for the API."""
    if not validation_status and not validation_json:
        return None
    payload = validation_json or {}
    return ValidationSummary(
        validation_status=validation_status or payload.get("validation_status", "uncertain"),
        confidence_level=float(payload.get("confidence_level", 0.5)),
        verified_claims=list(payload.get("verified_claims") or []),
        questionable_claims=list(payload.get("questionable_claims") or []),
        concerns=list(payload.get("concerns") or []),
        recommendations=list(payload.get("recommendations") or []),
    )
