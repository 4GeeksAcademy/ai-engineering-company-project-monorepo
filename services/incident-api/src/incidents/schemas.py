"""
Pydantic schemas for the Incident Analysis API responses.

These mirror the ``packages.shared.metrics.AnalysisMetrics`` model but are
exposed as JSON-serialisable API responses.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class SatisfactionResponse(BaseModel):
    scored_count: int
    total_closed: int
    average_score: float
    score_distribution: dict[int, int]


class RecordRow(BaseModel):
    """A single incident row returned to the frontend (no patient_id for PHI)."""

    incident_id: str
    date: str
    clinic_id: str
    country: str
    category: str
    description: str
    status: str
    satisfaction_score: str | None = None


class AnalysisResponse(BaseModel):
    """Full analysis result returned by the API."""

    total_processed: int
    valid_count: int
    invalid_count: int
    invalid_breakdown: dict[str, int]
    category_breakdown: dict[str, int]
    status_breakdown: dict[str, int]
    country_breakdown: dict[str, int]
    satisfaction: SatisfactionResponse | None = None
    records: list[RecordRow] = []


class ErrorResponse(BaseModel):
    detail: str
