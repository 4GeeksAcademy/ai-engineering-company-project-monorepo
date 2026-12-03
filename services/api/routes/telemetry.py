"""Temporary telemetry batch stub; persistence is a later milestone."""

from __future__ import annotations

import json
import logging
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator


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

    events: list[TelemetryEvent] = Field(min_length=1, max_length=20)


class TelemetryReceived(BaseModel):
    received: int


@router.post("/events", response_model=TelemetryReceived)
def receive_telemetry(payload: TelemetryBatch) -> TelemetryReceived:
    """Accept a batch only for this milestone's network verification."""
    for event in payload.events:
        logger.info("telemetry_received event_type=%s eventId=%s",
                    event.event_type, event.eventId)
    logger.info("telemetry_batch_received count=%d", len(payload.events))
    return TelemetryReceived(received=len(payload.events))


def telemetry_endpoint() -> str:
    """Read the environment pattern now, even though the stub does not forward."""
    return os.getenv("TELEMETRY_ENDPOINT", "")
