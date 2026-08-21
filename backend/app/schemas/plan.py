"""Pydantic schemas for planner, validator, and structured response outputs.

These models are the contract between the LLM service and the agents that
consume its output. Every method on ``LLMService`` that returns one of these
models parses the raw LLM text into the corresponding schema; if parsing
fails the caller falls back to a safe default rather than crashing the
analysis pipeline.
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

from pydantic import BaseModel, Field, ValidationError


class LLMParseError(Exception):
    """Raised when an LLM response cannot be parsed into the expected schema."""


def parse_json_block(raw: str) -> dict[str, Any]:
    """Extract and parse a JSON object from an LLM response.

    Handles three common shapes:
    1. Plain JSON: ``{"foo": "bar"}``
    2. Fenced code block: `` ```json\\n{...}\\n``` ``
    3. Prose with an embedded JSON object on its own line.

    Raises ``LLMParseError`` if no JSON object can be found or parsed.
    """
    if not raw or not raw.strip():
        raise LLMParseError("Empty LLM response")

    text = raw.strip()

    # Strip ```json ... ``` or ``` ... ``` fences.
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)

    # If the response is prose with an embedded JSON object, try to find the
    # outermost braces.
    if not text.startswith("{"):
        brace_match = re.search(r"\{.*\}", text, re.DOTALL)
        if brace_match:
            text = brace_match.group(0)

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LLMParseError(f"Could not parse JSON from LLM response: {exc}") from exc

    if not isinstance(parsed, dict):
        raise LLMParseError("LLM response is not a JSON object")

    return parsed


class PlanStep(BaseModel):
    """A single step inside an ``AnalysisPlan``."""

    step_number: int = Field(ge=1)
    description: str
    tool: str = Field(default="sql", pattern=r"^(sql|python)$")
    sql_template: Optional[str] = None


class AnalysisPlan(BaseModel):
    """Structured plan produced by the Analyst Planner agent."""

    interpretation: str
    primary_tool: str = Field(default="sql", pattern=r"^(sql|python|both)$")
    required_columns: list[str] = Field(default_factory=list)
    analysis_steps: list[PlanStep] = Field(default_factory=list)
    expected_output_type: str = Field(
        default="table",
        pattern=r"^(scalar|table|time_series|distribution|correlation)$",
    )
    visualization_suggested: bool = True
    complexity_score: float = Field(default=0.5, ge=0.0, le=1.0)


def default_plan(question: str) -> AnalysisPlan:
    """Return a minimal single-step plan used when the planner LLM is unavailable."""
    return AnalysisPlan(
        interpretation=question,
        primary_tool="sql",
        required_columns=[],
        analysis_steps=[
            PlanStep(
                step_number=1,
                description=question or "Answer the user's question.",
                tool="sql",
                sql_template=None,
            )
        ],
        expected_output_type="table",
        visualization_suggested=True,
        complexity_score=0.3,
    )


class ValidationReport(BaseModel):
    """Structured validation verdict from the Validation agent."""

    validation_status: str = Field(
        default="uncertain",
        pattern=r"^(valid|needs_revision|uncertain)$",
    )
    verified_claims: list[str] = Field(default_factory=list)
    questionable_claims: list[str] = Field(default_factory=list)
    confidence_level: float = Field(default=0.5, ge=0.0, le=1.0)
    concerns: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class StructuredResponse(BaseModel):
    """Business-oriented narrative produced by the Response Generator."""

    summary: str
    findings: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


def coerce_to_model(parsed: dict[str, Any], model_cls: type[BaseModel]) -> BaseModel:
    """Best-effort coercion of a parsed JSON dict into a Pydantic model.

    Missing fields fall back to defaults defined on the model, and unknown
    fields are ignored. ``LLMParseError`` is raised only when the input is so
    malformed that Pydantic's validation refuses outright (e.g. wrong type
    for a required field).
    """
    try:
        return model_cls.model_validate(parsed)
    except ValidationError as exc:
        raise LLMParseError(
            f"Could not coerce LLM output into {model_cls.__name__}: {exc}"
        ) from exc
