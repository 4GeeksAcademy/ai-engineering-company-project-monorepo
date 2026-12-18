"""Pydantic models for incident records and analysis results."""

from __future__ import annotations

import enum
import re
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


# ── Constants ───────────────────────────────────────────────

VALID_CLINICS: dict[str, str] = {
    "US-TX-01": "US",
    "US-TX-02": "US",
    "US-TX-03": "US",
    "US-FL-01": "US",
    "US-FL-02": "US",
    "US-FL-03": "US",
    "US-GA-01": "US",
    "US-GA-02": "US",
    "US-GA-03": "US",
    "UK-LON-01": "UK",
    "UK-LON-02": "UK",
    "UK-MAN-01": "UK",
}

VALID_CATEGORIES = frozenset({
    "APPOINTMENT",
    "BILLING",
    "CLINICAL_CARE",
    "ACCESSIBILITY",
    "ADMINISTRATIVE",
})

VALID_STATUSES = frozenset({"OPEN", "CLOSED", "DISCARDED"})

SCORE_MIN = 1
SCORE_MAX = 5
DESCRIPTION_MIN_LENGTH = 5

SCORE_LABELS = {
    1: "Very dissatisfied",
    2: "Dissatisfied",
    3: "Neutral",
    4: "Satisfied",
    5: "Very satisfied",
}

# Date format (YYYY-MM-DD)
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ── Validation error types ──────────────────────────────────


class InvalidReason(str, enum.Enum):
    INVALID_CLINIC = "Invalid or missing clinic_id"
    COUNTRY_MISMATCH = "Country/clinic mismatch"
    INVALID_CATEGORY = "Invalid or missing category"
    EMPTY_DESCRIPTION = "Empty description"
    MISSING_PATIENT_ID = "Missing patient_id"
    INVALID_DATE = "Invalid date format"
    CLOSED_NO_SCORE = "Closed case, no score"
    SCORE_OUT_OF_RANGE = "Satisfaction score out of range"


# ── Models ──────────────────────────────────────────────────


class IncidentRecord(BaseModel):
    """A single incident record from the CSV."""

    incident_id: str
    date: str
    clinic_id: str
    country: str
    category: str
    description: str
    status: str
    patient_id: str
    satisfaction_score: str | None = None

    model_config = {"extra": "ignore"}


class ValidationError(BaseModel):
    """A single validation error for a record."""

    incident_id: str
    reason: InvalidReason


class AnalysisMetrics(BaseModel):
    """Aggregated metrics computed on valid records."""

    total_processed: int = 0
    valid_count: int = 0
    invalid_count: int = 0
    invalid_breakdown: dict[str, int] = Field(default_factory=dict)
    category_breakdown: dict[str, int] = Field(default_factory=dict)
    status_breakdown: dict[str, int] = Field(default_factory=dict)
    country_breakdown: dict[str, int] = Field(default_factory=dict)
    satisfaction: SatisfactionMetrics | None = None


class SatisfactionMetrics(BaseModel):
    """Satisfaction score metrics for closed cases."""

    scored_count: int = 0
    total_closed: int = 0
    average_score: float = 0.0
    score_distribution: dict[int, int] = Field(default_factory=dict)
