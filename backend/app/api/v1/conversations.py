"""Conversation API endpoints (Phase 7).

Routes:

- ``POST   /api/v1/conversations``                          create thread
- ``GET    /api/v1/conversations``                          list user threads
- ``GET    /api/v1/conversations/{id}``                     thread + messages
- ``POST   /api/v1/conversations/{id}/messages``            append a turn
- ``POST   /api/v1/conversations/{id}/ask``                 ask + run analysis
                                                            (persists both
                                                            turns)
- ``DELETE /api/v1/conversations/{id}``                     soft delete

Every endpoint enforces ownership at the boundary so the service layer
never sees a conversation the caller doesn't own.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.database import get_db
from app.schemas.analysis import AnalysisResponse
from app.schemas.conversation import (
    AddMessageRequest,
    AskInConversationRequest,
    ConversationListResponse,
    ConversationResponse,
    ConversationWithMessagesResponse,
    CreateConversationRequest,
    conversation_to_response,
    conversation_with_messages,
)
from app.services.analysis_service import AnalysisService
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _get_owned_conversation(
    db: Session, conversation_id: str, user_id: str
):
    conversation = ConversationService.get_conversation(db, conversation_id)
    if not conversation or str(conversation.user_id) != str(user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )
    return conversation


def _analysis_to_response(analysis) -> AnalysisResponse:
    """Delegate to the analysis module's response shaper to keep payloads
    consistent between ``POST /analyses`` and ``POST /conversations/{id}/ask``.

    Defined here as a small wrapper so we don't reach into another module's
    private helper; the analysis module exposes :func:`_to_response`.
    """
    from app.api.v1.analysis import _to_response  # local import: avoid cycle

    return _to_response(analysis)


@router.post(
    "/",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    request: CreateConversationRequest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new conversation thread scoped to a dataset."""
    try:
        conversation = ConversationService.create_conversation(
            db,
            user_id=user_id,
            dataset_id=request.dataset_id,
            title=request.title,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return conversation_to_response(conversation)


@router.get("/", response_model=ConversationListResponse)
def list_conversations(
    dataset_id: str | None = Query(default=None),
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List conversations owned by the current user."""
    if dataset_id:
        rows = ConversationService.list_conversations_for_dataset(
            db, user_id, dataset_id
        )
    else:
        rows = ConversationService.list_conversations_for_user(db, user_id)
    return ConversationListResponse(
        conversations=[conversation_to_response(c) for c in rows]
    )


@router.get("/{conversation_id}", response_model=ConversationWithMessagesResponse)
def get_conversation(
    conversation_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return a conversation with its full message transcript."""
    conversation = _get_owned_conversation(db, conversation_id, user_id)
    # Eager-load messages in chronological order.
    conversation.messages = ConversationService.get_messages(db, conversation)
    return conversation_with_messages(conversation)


@router.post(
    "/{conversation_id}/messages",
    response_model=ConversationWithMessagesResponse,
)
def add_message(
    conversation_id: str,
    request: AddMessageRequest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Append a single turn to a conversation.

    Useful for free-form chat turns that don't trigger a full analysis
    (e.g. \"hi\" or \"thanks\"). When the turn should trigger an analysis,
    prefer :func:`ask_in_conversation`.
    """
    conversation = _get_owned_conversation(db, conversation_id, user_id)
    ConversationService.add_message(
        db, conversation, role="user", content=request.content
    )
    conversation.messages = ConversationService.get_messages(db, conversation)
    return conversation_with_messages(conversation)


@router.post(
    "/{conversation_id}/ask",
    response_model=AnalysisResponse,
    status_code=status.HTTP_201_CREATED,
)
def ask_in_conversation(
    conversation_id: str,
    request: AskInConversationRequest,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ask a question, run the analysis, persist both turns.

    Equivalent to ``POST /analyses`` with ``conversation_id`` set, but
    convenient from the chat UI as a single round-trip.
    """
    conversation = _get_owned_conversation(db, conversation_id, user_id)

    history = ConversationService.get_history_for_analysis(db, conversation)

    # Persist the user turn up-front so any downstream crash still keeps
    # the question in the thread (same policy as the analysis API).
    try:
        ConversationService.add_message(
            db, conversation, role="user", content=request.question
        )
    except Exception:
        pass

    analysis = AnalysisService.create_analysis_record(
        db, user_id, str(conversation.dataset_id), request.question
    )

    try:
        analysis = AnalysisService.run_analysis_pipeline(
            db, analysis, history=history
        )
    except Exception as exc:
        analysis.status = "failed"
        analysis.updated_at = analysis.updated_at or analysis.created_at
        db.add(analysis)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )

    # Append the assistant turn once the pipeline has succeeded.
    from app.api.v1.analysis import _conversation_assistant_text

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
        pass

    return _analysis_to_response(analysis)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    user_id: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Soft-delete a conversation (messages are preserved for audit)."""
    conversation = _get_owned_conversation(db, conversation_id, user_id)
    ConversationService.soft_delete_conversation(db, conversation)
    return None
