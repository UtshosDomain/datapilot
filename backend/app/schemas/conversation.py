"""Pydantic schemas for Phase 7 conversations and messages."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------


class CreateConversationRequest(BaseModel):
    """Body for ``POST /api/v1/conversations``."""

    dataset_id: str
    title: Optional[str] = None


class AddMessageRequest(BaseModel):
    """Body for ``POST /api/v1/conversations/{id}/messages``."""

    content: str = Field(min_length=1)


class AskInConversationRequest(BaseModel):
    """Body for ``POST /api/v1/conversations/{id}/ask``.

    Asks a question, runs the analysis pipeline, persists the user +
    assistant turns, and returns the resulting analysis.
    """

    question: str = Field(min_length=1)


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    analysis_id: Optional[str] = None
    created_at: str


class ConversationResponse(BaseModel):
    id: str
    user_id: str
    dataset_id: str
    title: Optional[str] = None
    created_at: str
    updated_at: Optional[str] = None


class ConversationWithMessagesResponse(ConversationResponse):
    messages: list[MessageResponse] = Field(default_factory=list)


class ConversationListResponse(BaseModel):
    conversations: list[ConversationResponse] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def message_to_response(message: Any) -> MessageResponse:
    """Map a ``Message`` ORM row to the API response schema."""
    return MessageResponse(
        id=str(message.id),
        conversation_id=str(message.conversation_id),
        role=message.role,
        content=message.content,
        analysis_id=str(message.analysis_id) if message.analysis_id else None,
        created_at=message.created_at.isoformat()
        if message.created_at is not None
        else "",
    )


def conversation_to_response(conversation: Any) -> ConversationResponse:
    """Map a ``Conversation`` ORM row to the API response schema."""
    return ConversationResponse(
        id=str(conversation.id),
        user_id=str(conversation.user_id),
        dataset_id=str(conversation.dataset_id),
        title=conversation.title,
        created_at=conversation.created_at.isoformat()
        if conversation.created_at is not None
        else "",
        updated_at=conversation.updated_at.isoformat()
        if conversation.updated_at is not None
        else None,
    )


def conversation_with_messages(
    conversation: Any,
) -> ConversationWithMessagesResponse:
    """Map a conversation with its eagerly-loaded messages."""
    base = conversation_to_response(conversation).model_dump()
    base["messages"] = [
        message_to_response(m).model_dump() for m in (conversation.messages or [])
    ]
    return ConversationWithMessagesResponse.model_validate(base)
