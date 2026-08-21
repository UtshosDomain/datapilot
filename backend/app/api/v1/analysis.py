"""Analysis API endpoints (Phase 6 + Phase 7 history)."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.database import get_db
from app.models.dataset import Dataset
from app.schemas.analysis import (
    AnalysisResponse,
    CreateAnalysisRequest,
    StepLogEntry,
    build_plan_summary,
    build_validation_summary,
)
from app.services.analysis_service import AnalysisService
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/analyses", tags=["analyses"])

logger = logging.getLogger(__name__)

# ValueError messages raised deliberately by our own services are safe to
# show to users; anything else is treated as an internal failure.
_SAFE_PIPELINE_ERRORS = {
    "Dataset not found",
    "Dataset file not found",
}


def _to_response(analysis, slim: bool = False) -> AnalysisResponse:
    result_json = analysis.result_json
    if slim and isinstance(result_json, dict):
        # List views only need a preview; shipping every row of every result
        # made the analyses index payload grow without bound.
        trimmed = dict(result_json)
        rows = trimmed.get("rows")
        if isinstance(rows, list):
            trimmed["rows"] = rows[:5]
            trimmed["rows_truncated"] = len(rows) > 5
        result_json = trimmed

    payload = {
        "id": str(analysis.id),
        "dataset_id": str(analysis.dataset_id),
        "question": analysis.question,
        "status": analysis.status,
        "sql_query": analysis.sql_query,
        "result_json": result_json,
        "chart_json": None if slim else analysis.chart_json,
        "summary_text": getattr(analysis, "summary_text", None),
        "findings": list(getattr(analysis, "findings", None) or []),
        "recommendations": list(getattr(analysis, "recommendations", None) or []),
        "created_at": analysis.created_at.isoformat(),
        "updated_at": analysis.updated_at.isoformat() if analysis.updated_at else None,
    }

    plan = build_plan_summary(getattr(analysis, "plan_json", None))
    validation = build_validation_summary(
        getattr(analysis, "validation_status", None),
        getattr(analysis, "validation_json", None),
    )

    steps: list[StepLogEntry] = []
    validation_json = getattr(analysis, "validation_json", None) or {}
    raw_steps = validation_json.get("steps") or []
    for raw in raw_steps:
        try:
            steps.append(StepLogEntry.model_validate(raw))
        except Exception:
            # Skip malformed entries instead of failing the whole response.
            continue

    payload["plan"] = plan
    payload["validation"] = validation
    payload["steps"] = steps

    return AnalysisResponse.model_validate(payload)


def _conversation_assistant_text(analysis) -> str:
    """Render the analysis as a single assistant-turn message for the chat."""
    parts: list[str] = []
    summary = getattr(analysis, "summary_text", None)
    if summary:
        parts.append(summary)
    findings = list(getattr(analysis, "findings", None) or [])
    if findings:
        parts.append("\n".join(f"- {f}" for f in findings))
    return "\n\n".join(parts).strip()


@router.post("/", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
def create_analysis(
    request: CreateAnalysisRequest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create an analysis request and run the Phase 6 pipeline.

    The pipeline runs Plan -> Execute -> Respond -> Validate. Any LLM
    failure is caught inside the orchestrator and degraded to a safe
    fallback so the user always receives a usable response (unless the
    SQL execution itself fails, which is a true error).

    Phase 7: if ``conversation_id`` is provided, the planner is primed with
    the conversation's recent turns and the user/assistant turns are
    appended back to the conversation.
    """
    dataset = db.query(Dataset).filter(Dataset.id == request.dataset_id).first()
    if not dataset or str(dataset.user_id) != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found"
        )

    # Phase 7: resolve the optional conversation up-front so we can fetch
    # history and reuse the same ORM session for the message persistence at
    # the end of this handler.
    conversation = None
    history: list[dict] = []
    if request.conversation_id:
        conversation = ConversationService.get_conversation(
            db, request.conversation_id
        )
        if (
            not conversation
            or str(conversation.user_id) != user_id
            or str(conversation.dataset_id) != str(request.dataset_id)
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )
        history = ConversationService.get_history_for_analysis(db, conversation)

    analysis = AnalysisService.create_analysis_record(
        db, user_id, request.dataset_id, request.question
    )

    # Phase 7: persist the user turn *before* the analysis so any crash in
    # the pipeline still leaves the user's question visible in the thread.
    if conversation is not None:
        try:
            ConversationService.add_message(
                db, conversation, role="user", content=request.question
            )
        except Exception:
            # Persistence of the user turn must never block the analysis.
            pass

    try:
        analysis = AnalysisService.run_analysis_pipeline(db, analysis, history=history)
    except Exception as exc:
        logger.exception("Analysis pipeline failed")
        analysis.status = "failed"
        analysis.updated_at = analysis.updated_at or analysis.created_at
        db.add(analysis)
        db.commit()
        detail = str(exc) if str(exc) in _SAFE_PIPELINE_ERRORS else (
            "The analysis could not be completed. Please try rephrasing your question."
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)

    # Phase 7: append the assistant turn once the pipeline has succeeded.
    if conversation is not None:
        assistant_text = _conversation_assistant_text(analysis) or (
            f"Analysis completed for: {request.question!r}."
        )
        try:
            ConversationService.add_message(
                db,
                conversation,
                role="assistant",
                content=assistant_text,
                analysis=analysis,
            )
        except Exception:
            # Same policy: a chat-persistence failure never breaks the API.
            pass

    return _to_response(analysis)


@router.get("/", response_model=list[AnalysisResponse])
def list_analyses(
    dataset_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List analyses for the current user, optionally filtered by dataset.

    Results are paginated (`limit`/`offset`) and returned in "slim" form:
    result rows and chart specs are trimmed so the index stays fast. Fetch a
    single analysis by ID for the full result set.
    """
    if dataset_id:
        analyses = AnalysisService.list_analyses_for_dataset(
            db, user_id, dataset_id, limit=limit, offset=offset
        )
    else:
        analyses = AnalysisService.list_analyses(db, user_id, limit=limit, offset=offset)
    return [_to_response(a, slim=True) for a in analyses]


@router.get("/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(
    analysis_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get analysis results by ID."""
    analysis = AnalysisService.get_analysis(db, analysis_id)
    if not analysis or str(analysis.user_id) != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found"
        )

    return _to_response(analysis)
