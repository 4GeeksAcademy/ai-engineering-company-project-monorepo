"""Validated, append-only telemetry batch ingestion."""

from __future__ import annotations

import json
import logging
import os
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, ValidationError, ValidationInfo, field_validator
from sqlalchemy import insert
from sqlmodel import Session

import database
from models import TelemetryRecord


router = APIRouter(prefix="/telemetry", tags=["telemetry"])
logger = logging.getLogger("telemetry.capture")


FORBIDDEN_PROPERTY_KEYS = {
    "email",
    "name",
    "patient_name",
    "password",
    "token",
    "access_token",
    "medical_record_id",
    "diagnosis",
}

SCHEMA_PATH = Path(__file__).resolve(
).parents[3] / "docs" / "telemetry" / "event-schemas.json"
with SCHEMA_PATH.open("r", encoding="utf-8") as schema_file:
    EVENT_SCHEMAS = json.load(schema_file)["events"]


def _validate_property_schema(event_type: str, properties: dict[str, Any]) -> dict[str, Any]:
    contract = EVENT_SCHEMAS.get(event_type)
    if contract is None:
        raise ValueError(
            "Telemetry event_type is not in the approved event catalogue")

    property_contract = contract["properties"]
    unexpected = set(properties) - set(property_contract["properties"])
    if unexpected:
        raise ValueError(
            "Telemetry properties contain keys outside the event allowlist")

    missing = set(property_contract["required"]) - set(properties)
    if missing:
        raise ValueError("Telemetry properties are missing required keys")

    forbidden = FORBIDDEN_PROPERTY_KEYS.intersection(properties)
    if forbidden:
        raise ValueError(
            "Telemetry properties contain forbidden sensitive keys")

    for key, value in properties.items():
        rules = property_contract["properties"][key]
        expected_type = rules["type"]
        if expected_type == "string" and not isinstance(value, str):
            raise ValueError(f"Telemetry property {key} must be a string")
        if expected_type == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
            raise ValueError(f"Telemetry property {key} must be an integer")
        if expected_type == "number" and (not isinstance(value, (int, float)) or isinstance(value, bool)):
            raise ValueError(f"Telemetry property {key} must be a number")
        if "enum" in rules and value not in rules["enum"]:
            raise ValueError(
                f"Telemetry property {key} has an unsupported value")
        if "minimum" in rules and value < rules["minimum"]:
            raise ValueError(f"Telemetry property {key} is below the minimum")
        if rules.get("format") == "date":
            date.fromisoformat(value)

    return properties


class TelemetryEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    eventId: UUID
    timestamp: datetime
    sessionId: UUID
    userId: UUID
    event_type: str = Field(pattern=r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)+$")
    schemaVersion: str = Field(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")
    requestId: str = Field(min_length=1)
    properties: dict[str, Any]

    @field_validator("properties")
    @classmethod
    def validate_allowlist(cls, properties: dict[str, Any], info: ValidationInfo) -> dict[str, Any]:
        event_type = info.data.get("event_type")
        if not isinstance(event_type, str):
            return properties
        return _validate_property_schema(event_type, properties)


class TelemetryBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    events: list[Any] = Field(min_length=1, max_length=20)


class TelemetryReceived(BaseModel):
    received: int
    stored: int
    rejected: int


def persist_telemetry_events(session: Session, raw_events: list[Any]) -> TelemetryReceived:
    """Validate events independently and persist accepted events in one insert."""
    rows: list[dict[str, Any]] = []
    rejected = 0
    for raw_event in raw_events:
        try:
            event = TelemetryEvent.model_validate(raw_event)
        except ValidationError:
            rejected += 1
            continue

        numeric_value = next(
            (
                event.properties[key]
                for key in ("metric_value", "duration_ms", "quantity")
                if key in event.properties
                and isinstance(event.properties[key], (int, float))
                and not isinstance(event.properties[key], bool)
            ),
            None,
        )
        level = "error" if event.event_type in {
            "api_request_failed", "frontend_error_caught"
        } else "warn" if event.event_type.endswith(("_failed", "_rejected")) else "info"
        timestamp = event.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        rows.append(
            {
                "id": uuid4(),
                "timestamp": timestamp,
                "service": "backoffice",
                "event_type": event.event_type,
                "level": level,
                "value": numeric_value,
                "message": None,
                "tags": {
                    "eventId": str(event.eventId),
                    "sessionId": str(event.sessionId),
                    "userId": str(event.userId),
                    "schemaVersion": event.schemaVersion,
                    "requestId": event.requestId,
                    **event.properties,
                },
            }
        )

    if rows:
        session.execute(insert(TelemetryRecord).values(rows))
        session.commit()

    received = len(raw_events)
    logger.info("telemetry_batch_processed received=%d stored=%d rejected=%d",
                received, len(rows), rejected)
    return TelemetryReceived(received=received, stored=len(rows), rejected=rejected)


@router.post("/events", response_model=TelemetryReceived)
def receive_telemetry(
    payload: TelemetryBatch,
    session: Session = Depends(database.get_db),
) -> TelemetryReceived:
    return persist_telemetry_events(session, payload.events)


def telemetry_endpoint() -> str:
    """Read the environment pattern now, even though the stub does not forward."""
    return os.getenv("TELEMETRY_ENDPOINT", "")
