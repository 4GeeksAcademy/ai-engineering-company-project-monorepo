"""Validation and storage of telemetry batches (POST /telemetry/events).

Events are validated one by one with `TelemetryEvent.model_validate`, so an invalid event is
rejected without cancelling its batch. The valid ones go to `telemetry_events` in a single
multi-row INSERT (one transaction per batch, not per event).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from sqlalchemy.dialects import postgresql, sqlite
from sqlmodel import Session

from database import get_engine
from telemetry_models import TelemetryEventRow
from telemetry_schemas import TelemetryEvent

ALLOWLISTS_PATH = Path(__file__).resolve().parent / "telemetry_allowlists.json"


@lru_cache
def allowlists() -> dict[str, frozenset[str]]:
    """event_type -> allowed `properties` keys (copy of x-propertyAllowlist in docs/telemetry/event-schemas.json)."""
    raw = json.loads(ALLOWLISTS_PATH.read_text(encoding="utf-8"))
    return {event_type: frozenset(keys) for event_type, keys in raw.items()}


@dataclass(frozen=True)
class BatchResult:
    received: int
    stored: int
    rejected: int


def to_row(event: TelemetryEvent, allowed: frozenset[str]) -> dict[str, Any]:
    return {
        "event_id": event.eventId,
        "timestamp": datetime.fromisoformat(event.timestamp).astimezone(UTC),
        "event_type": event.event_type,
        "service": event.source,
        "user_id": event.userId,
        "session_id": event.sessionId,
        # Only allowlisted keys are persisted: anything else (a leaked field) is dropped, never stored.
        "tags": {key: value for key, value in event.properties.items() if key in allowed},
    }


def parse_events(raw_events: list[Any]) -> tuple[list[dict[str, Any]], int]:
    """Validate each raw event on its own. Returns (rows to insert, number rejected)."""
    rows: list[dict[str, Any]] = []
    rejected = 0
    allowed_by_type = allowlists()
    for raw in raw_events:
        try:
            event = TelemetryEvent.model_validate(raw)
        except ValidationError:
            rejected += 1
            continue
        allowed = allowed_by_type.get(event.event_type)
        if allowed is None:  # well-formed, but not an event of the catalogue
            rejected += 1
            continue
        rows.append(to_row(event, allowed))
    return rows, rejected


def bulk_insert(rows: list[dict[str, Any]]) -> int:
    """Insert all rows in one statement and one transaction; a repeated event_id is skipped (retries are idempotent)."""
    if not rows:
        return 0
    engine = get_engine()
    dialect = postgresql if engine.dialect.name == "postgresql" else sqlite
    statement = dialect.insert(TelemetryEventRow.__table__).values(rows).on_conflict_do_nothing(index_elements=["event_id"])
    with Session(engine) as session:
        result = session.execute(statement)
        session.commit()
    return result.rowcount


def store_batch(raw_events: list[Any]) -> BatchResult:
    rows, rejected = parse_events(raw_events)
    # A batch can repeat an eventId (client retry): keep the first, so the multi-row INSERT has no self-conflict.
    unique = list({row["event_id"]: row for row in reversed(rows)}.values())[::-1]
    return BatchResult(received=len(raw_events), stored=bulk_insert(unique), rejected=rejected)
