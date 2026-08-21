"""ID coercion helpers.

SQLAlchemy 2.0's ``Uuid`` type (which the postgresql dialect's ``UUID``
derives from) requires actual ``uuid.UUID`` objects at bind time on
backends without native UUID support. API path params and JSON fields
arrive as strings, so every service that filters or inserts by an ID must
coerce first — this module is the single place that logic lives.
"""
from __future__ import annotations

import uuid


def coerce_uuid(value: uuid.UUID | str | None) -> uuid.UUID:
    """Coerce an incoming ID to ``uuid.UUID``.

    Raises ``ValueError`` for malformed/missing IDs so callers can map the
    failure onto a 404 (or ignore it when filtering).
    """
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        raise ValueError(f"Invalid id: {value!r}")
