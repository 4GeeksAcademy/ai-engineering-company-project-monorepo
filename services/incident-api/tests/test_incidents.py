"""
Tests for the Incident Analysis API endpoints and shared logic.

These tests use FastAPI's TestClient for integration-level checks and
unit-test the shared validation/metrics modules directly.
"""

from __future__ import annotations
from packages.shared.loader import load_records_from_text
from packages.shared.metrics import (
    compute_metrics,
    compute_invalid_breakdown,
    percent_str,
)
from packages.shared.validator import validate_record
from packages.shared.models import (
    IncidentRecord,
    InvalidReason,
    ValidationError,
    VALID_CATEGORIES,
    VALID_CLINICS,
    VALID_STATUSES,
)
from src.app import app
from src.incidents.router import get_current_admin, _analysis_by_admin
from src.common.settings import settings

import csv
import io
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

# ── Ensure imports from the monorepo root work ──────────────
_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))


client = TestClient(app)


@pytest.fixture(autouse=True)
def _authenticated_admin_and_empty_cache():
    """Keep domain tests focused while exercising admin-scoped cache behavior."""
    app.dependency_overrides[get_current_admin] = lambda: {"id": "test-admin", "role": "admin"}
    _analysis_by_admin.clear()
    yield
    app.dependency_overrides.pop(get_current_admin, None)
    _analysis_by_admin.clear()


# =========================================================================
# Sample data helpers
# =========================================================================

def _csv_text(rows: list[dict[str, str]]) -> str:
    """Build a CSV string from a list of dicts, including a header row."""
    if not rows:
        return ""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


_VALID_ROW = {
    "incident_id": "INC-001",
    "date": "2026-06-15",
    "clinic_id": "US-TX-01",
    "country": "US",
    "category": "BILLING",
    "description": "Patient was billed incorrectly for a routine check-up visit.",
    "status": "OPEN",
    "patient_id": "PAT-123456",
    "satisfaction_score": "",
}

_CLOSED_ROW = {
    **_VALID_ROW,
    "incident_id": "INC-002",
    "status": "CLOSED",
    "satisfaction_score": "4",
}


# =========================================================================
# API endpoint tests
# =========================================================================


def test_a_export_no_analysis():
    """
    GET /api/incidents/results/export before any analysis returns 404.

    NOTE: this test must run FIRST before any ``/api/incidents/analyze``
    call populates the global ``_last_analysis`` cache.
    """
    response = client.get("/api/incidents/results/export")
    assert response.status_code == 404


def test_health_check():
    """The root endpoint returns service metadata."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "running"
    assert "version" in data


def test_analyze_empty_file():
    """Uploading an empty file returns 400."""
    response = client.post(
        "/api/incidents/analyze",
        files={"file": ("empty.csv", "", "text/csv")},
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_analyze_no_file():
    """POST without a file attachment returns 422 (FastAPI validation)."""
    response = client.post("/api/incidents/analyze")
    assert response.status_code == 422


def test_analyze_non_csv_extension():
    """Uploading a non-CSV file raises 400."""
    response = client.post(
        "/api/incidents/analyze",
        files={"file": ("data.txt", "a,b,c\n1,2,3", "text/plain")},
    )
    assert response.status_code == 400
    assert "CSV" in response.json()["detail"]


def test_analyze_single_valid_csv():
    """A CSV with one valid record returns analysis with 1 valid, 0 invalid."""
    csv_content = _csv_text([_VALID_ROW])
    response = client.post(
        "/api/incidents/analyze",
        files={"file": ("data.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_processed"] == 1
    assert data["valid_count"] == 1
    assert data["invalid_count"] == 0


def test_analyze_with_invalid_records():
    """Invalid records are counted in invalid_count and breakdown."""
    bad = {**_VALID_ROW, "incident_id": "INC-BAD", "clinic_id": "INVALID"}
    csv_content = _csv_text([_VALID_ROW, bad])
    response = client.post(
        "/api/incidents/analyze",
        files={"file": ("data.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_processed"] == 2
    assert data["valid_count"] == 1
    assert data["invalid_count"] == 1
    assert data["invalid_breakdown"].get(
        "Invalid or missing clinic_id", 0) == 1


def test_analyze_closed_with_satisfaction():
    """Closed records with a satisfaction score contribute to scoring."""
    csv_content = _csv_text([_CLOSED_ROW])
    response = client.post(
        "/api/incidents/analyze",
        files={"file": ("data.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid_count"] == 1
    sat = data["satisfaction"]
    assert sat is not None
    assert sat["total_closed"] == 1
    assert sat["scored_count"] == 1
    assert sat["average_score"] == 4.0


def test_export_after_analyze():
    """After a successful analysis, export returns a CSV with results."""
    csv_content = _csv_text([_VALID_ROW, _CLOSED_ROW])
    client.post(
        "/api/incidents/analyze",
        files={"file": ("data.csv", csv_content, "text/csv")},
    )
    response = client.get("/api/incidents/results/export")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    body = response.text
    assert "total_records" in body
    assert "valid_records" in body
    assert "satisfaction_average" in body


def test_incident_identity_validation_fails_closed(monkeypatch):
    from fastapi import HTTPException

    monkeypatch.setattr(settings, "identity_service_token", "service-secret")
    with pytest.raises(HTTPException) as missing:
        get_current_admin(None)
    assert missing.value.status_code == 401

    monkeypatch.setattr(settings, "identity_service_token", "")
    with pytest.raises(HTTPException) as unconfigured:
        get_current_admin("Bearer user-token")
    assert unconfigured.value.status_code == 503


def test_incident_identity_rejects_non_admin(monkeypatch):
    from types import SimpleNamespace
    from fastapi import HTTPException

    import src.incidents.router as incident_router

    monkeypatch.setattr(settings, "identity_service_token", "service-secret")
    monkeypatch.setattr(
        incident_router.httpx,
        "get",
        lambda *args, **kwargs: SimpleNamespace(status_code=200, json=lambda: {"id": "user-1", "role": "user"}),
    )
    with pytest.raises(HTTPException) as rejected:
        get_current_admin("Bearer user-token")
    assert rejected.value.status_code == 403


def test_incident_analysis_cache_is_isolated_by_admin():
    content = _csv_text([_VALID_ROW])
    response = client.post(
        "/api/incidents/analyze",
        files={"file": ("data.csv", content, "text/csv")},
    )
    assert response.status_code == 200
    app.dependency_overrides[get_current_admin] = lambda: {"id": "different-admin", "role": "admin"}
    assert client.get("/api/incidents/results/export").status_code == 404


# =========================================================================
# Shared models & validator unit tests
# =========================================================================


class TestValidateRecord:
    """Unit tests for the per-record validation logic."""

    def test_valid_record(self):
        errors = validate_record(IncidentRecord(**_VALID_ROW))
        assert errors == []

    def test_invalid_clinic(self):
        row = dict(_VALID_ROW, clinic_id="INVALID")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.INVALID_CLINIC in errors

    def test_empty_clinic(self):
        row = dict(_VALID_ROW, clinic_id="")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.INVALID_CLINIC in errors

    def test_country_mismatch(self):
        """Clinic US-TX-01 expects US; providing UK should mismatch."""
        row = dict(_VALID_ROW, country="UK")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.COUNTRY_MISMATCH in errors

    def test_invalid_category(self):
        row = dict(_VALID_ROW, category="NONEXISTENT")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.INVALID_CATEGORY in errors

    def test_invalid_date(self):
        row = dict(_VALID_ROW, date="not-a-date")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.INVALID_DATE in errors

    def test_empty_date(self):
        row = dict(_VALID_ROW, date="")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.INVALID_DATE in errors

    def test_empty_description(self):
        row = dict(_VALID_ROW, description="")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.EMPTY_DESCRIPTION in errors

    def test_short_description(self):
        row = dict(_VALID_ROW, description="abc")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.EMPTY_DESCRIPTION in errors

    def test_missing_patient_id(self):
        row = dict(_VALID_ROW, patient_id="")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.MISSING_PATIENT_ID in errors

    def test_invalid_patient_id_format(self):
        row = dict(_VALID_ROW, patient_id="not-a-patient-id")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.MISSING_PATIENT_ID in errors

    def test_closed_no_score(self):
        row = dict(_VALID_ROW, status="CLOSED", satisfaction_score="")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.CLOSED_NO_SCORE in errors

    def test_closed_with_good_score(self):
        row = dict(_VALID_ROW, status="CLOSED", satisfaction_score="5")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.CLOSED_NO_SCORE not in errors
        assert InvalidReason.SCORE_OUT_OF_RANGE not in errors

    def test_score_out_of_range(self):
        row = dict(_VALID_ROW, status="CLOSED", satisfaction_score="6")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.SCORE_OUT_OF_RANGE in errors

    def test_score_below_min(self):
        row = dict(_VALID_ROW, status="CLOSED", satisfaction_score="0")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.SCORE_OUT_OF_RANGE in errors

    def test_score_non_numeric(self):
        row = dict(_VALID_ROW, status="CLOSED", satisfaction_score="N/A")
        errors = validate_record(IncidentRecord(**row))
        assert InvalidReason.SCORE_OUT_OF_RANGE in errors


class TestComputeMetrics:
    """Unit tests for the metrics aggregation layer."""

    def test_all_valid(self):
        records = [IncidentRecord(**_VALID_ROW), IncidentRecord(**_CLOSED_ROW)]
        metrics = compute_metrics(records, [])
        assert metrics.total_processed == 2
        assert metrics.valid_count == 2
        assert metrics.invalid_count == 0

    def test_satisfaction_metrics(self):
        records = [IncidentRecord(**_CLOSED_ROW)]
        metrics = compute_metrics(records, [])
        assert metrics.satisfaction is not None
        assert metrics.satisfaction.scored_count == 1
        assert metrics.satisfaction.total_closed == 1
        assert metrics.satisfaction.average_score == 4.0

    def test_invalid_breakdown(self):
        e1 = ValidationError(
            incident_id="INC-1", reason=InvalidReason.INVALID_CLINIC)
        e2 = ValidationError(
            incident_id="INC-2", reason=InvalidReason.INVALID_CLINIC)
        e3 = ValidationError(
            incident_id="INC-3", reason=InvalidReason.INVALID_DATE)
        breakdown = compute_invalid_breakdown([e1, e2, e3])
        assert breakdown["Invalid or missing clinic_id"] == 2
        assert breakdown["Invalid date format"] == 1


class TestPercentStr:
    def test_half(self):
        assert percent_str(50, 100) == "50.0%"

    def test_zero_total(self):
        assert percent_str(10, 0) == "0.0%"

    def test_rounding(self):
        assert percent_str(1, 3) == "33.3%"


class TestLoadRecords:
    """Unit tests for CSV loading."""

    def test_loads_valid_csv(self):
        text = _csv_text([_VALID_ROW])
        records = load_records_from_text(text)
        assert len(records) == 1
        assert records[0].incident_id == "INC-001"

    def test_empty_text_yields_empty_list(self):
        records = load_records_from_text("")
        assert records == []
