"""
Incident analysis API router.

Endpoints
---------
POST /api/incidents/analyze
    Upload a CSV file and receive a full analysis summary (JSON).
GET  /api/incidents/results/export
    Download the last analysis results as a CSV file.
GET  /api/incidents/sample
    Analyse the bundled sample CSV and return results.
"""

from __future__ import annotations

import csv
import io
import logging
import sys
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from src.common.settings import settings

# ---------------------------------------------------------------------------
# Ensure the monorepo root is on sys.path so that ``packages.shared`` is
# importable regardless of how the service is launched.
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from packages.shared.validator import validate_record
from packages.shared.models import ValidationError
from packages.shared.metrics import compute_metrics, percent_str
from packages.shared.loader import load_records_from_file, load_records_from_text

from .schemas import AnalysisResponse, ErrorResponse, RecordRow, SatisfactionResponse

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(prefix="/api/incidents", tags=["incidents"])

# In-memory cache of the last analysis (for the CSV export endpoint)
_analysis_by_admin: dict[str, AnalysisResponse] = {}


def get_current_admin(authorization: str | None = Header(default=None)) -> dict[str, str]:
    """Validate a bearer token against the Supplier API and require ADMIN."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    if not settings.identity_service_token:
        raise HTTPException(status_code=503, detail="Identity service authentication is not configured")
    try:
        response = httpx.get(
            f"{settings.identity_api_url.rstrip('/')}/auth/validate",
            headers={"Authorization": authorization, "X-Identity-Service-Token": settings.identity_service_token},
            timeout=3.0,
        )
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail="Identity service unavailable") from exc
    if response.status_code == 401:
        raise HTTPException(status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    if response.status_code >= 500:
        raise HTTPException(status_code=503, detail="Identity service unavailable")
    if response.status_code != 200:
        raise HTTPException(status_code=503, detail="Identity service rejected the request")
    try:
        identity = response.json()
    except ValueError as exc:
        raise HTTPException(status_code=503, detail="Identity service returned an invalid response") from exc
    if not isinstance(identity, dict) or not identity.get("id"):
        raise HTTPException(status_code=503, detail="Identity service returned an invalid response")
    if identity.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return {"id": str(identity["id"]), "role": "admin"}


def _records_to_rows(records: list) -> list[RecordRow]:
    """Convert IncidentRecord list to RecordRow list (no patient_id for PHI)."""
    return [
        RecordRow(
            incident_id=r.incident_id,
            date=r.date,
            clinic_id=r.clinic_id,
            country=r.country,
            category=r.category,
            description=r.description,
            status=r.status,
            satisfaction_score=r.satisfaction_score,
        )
        for r in records
    ]


def _build_export_csv(ar: AnalysisResponse) -> str:
    """Build a CSV string from an AnalysisResponse for export/download."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["metric", "value", "percentage"])
    rows: list[list[str]] = [
        ["total_records", str(ar.total_processed), ""],
        ["valid_records", str(ar.valid_count), ""],
        ["invalid_records", str(ar.invalid_count), ""],
    ]

    for rule, count in sorted(ar.invalid_breakdown.items()):
        safe = rule.lower().replace(" ", "_").replace("/", "_").replace(",", "")
        rows.append([f"invalid_{safe}", str(count), ""])

    for cat in ["APPOINTMENT", "BILLING", "CLINICAL_CARE", "ACCESSIBILITY", "ADMINISTRATIVE"]:
        cnt = ar.category_breakdown.get(cat, 0)
        pct = percent_str(cnt, ar.valid_count) if ar.valid_count else "0.0%"
        rows.append([f"category_{cat}", str(cnt), pct])

    for st in ["OPEN", "CLOSED", "DISCARDED"]:
        cnt = ar.status_breakdown.get(st, 0)
        pct = percent_str(cnt, ar.valid_count) if ar.valid_count else "0.0%"
        rows.append([f"status_{st}", str(cnt), pct])

    for co in ["US", "UK"]:
        cnt = ar.country_breakdown.get(co, 0)
        pct = percent_str(cnt, ar.valid_count) if ar.valid_count else "0.0%"
        rows.append([f"country_{co}", str(cnt), pct])

    sat = ar.satisfaction
    if sat:
        rows.append(["satisfaction_scored", str(sat.scored_count), ""])
        rows.append(["satisfaction_total_closed", str(sat.total_closed), ""])
        rows.append(["satisfaction_average", f"{sat.average_score:.2f}", ""])
        for score in range(1, 6):
            cnt = sat.score_distribution.get(score, 0)
            rows.append([f"satisfaction_score_{score}", str(cnt), ""])

    writer.writerows(rows)
    return output.getvalue()


# ── Endpoints ───────────────────────────────────────────────


@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Upload a CSV incident file and get analysis results",
)
async def analyze_incidents(file: UploadFile = File(...), admin: dict[str, str] = Depends(get_current_admin)) -> AnalysisResponse:
    """
    Accept a CSV file of incident records, validate every row, and return a
    complete analysis summary as JSON.

    The CSV must contain the columns:
        incident_id, patient_id, clinic_id, country, category, status,
        description, created_at, satisfaction_score

    Protected Health Information (patient_id) is NEVER returned in the response.
    """
    # ── Validate file extension ──
    if not (file.filename and file.filename.endswith(".csv")):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are accepted.",
        )

    # ── Enforce file size limit ──
    MAX_SIZE = 50 * 1024 * 1024  # 50 MB
    content_type = file.content_type or ""
    if "multipart" not in content_type and "text" not in content_type and "octet-stream" not in content_type and "csv" not in content_type.lower():
        # Allow unknown content types through; validation below handles non-CSV content.
        pass

    raw = await file.read()
    if len(raw) > MAX_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_SIZE // (1024 * 1024)} MB.",
        )

    if not raw:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File encoding not supported. Please use UTF-8.",
        )

    # ── Parse ──
    try:
        records = load_records_from_text(text)
    except csv.Error as exc:
        raise HTTPException(
            status_code=400,
            detail="Could not parse CSV: invalid format",
        ) from exc

    if not records:
        raise HTTPException(
            status_code=400,
            detail="The CSV file contains no records.",
        )

    # ── Validate ──
    errors_map: dict[str, list] = {}
    for rec in records:
        errs = validate_record(rec)
        if errs:
            errors_map[rec.incident_id] = errs

    validation_errors: list[ValidationError] = []
    for rec in records:
        errs = errors_map.get(rec.incident_id, [])
        if errs:
            validation_errors.append(
                ValidationError(incident_id=rec.incident_id, reason=errs[0])
            )

    # ── Compute metrics ──
    metrics = compute_metrics(records, validation_errors)

    # ── Build response ──
    sat = metrics.satisfaction
    sat_resp = None
    if sat:
        sat_resp = SatisfactionResponse(
            scored_count=sat.scored_count,
            total_closed=sat.total_closed,
            average_score=sat.average_score,
            score_distribution=sat.score_distribution,
        )

    result = AnalysisResponse(
        total_processed=metrics.total_processed,
        valid_count=metrics.valid_count,
        invalid_count=metrics.invalid_count,
        invalid_breakdown=metrics.invalid_breakdown,
        category_breakdown=metrics.category_breakdown,
        status_breakdown=metrics.status_breakdown,
        country_breakdown=metrics.country_breakdown,
        satisfaction=sat_resp,
        records=_records_to_rows(records),
    )

    # Cache for CSV export
    _analysis_by_admin[admin["id"]] = result

    return result


@router.get(
    "/results/export",
    summary="Download the last analysis results as a CSV file",
    responses={
        200: {
            "description": "CSV file with analysis results",
            "content": {"text/csv": {}},
        },
        404: {"model": ErrorResponse},
    },
)
async def export_results(admin: dict[str, str] = Depends(get_current_admin)) -> StreamingResponse:
    """
    Download the results of the most recent analysis as a CSV file with columns:
        metric, value, percentage
    """
    analysis = _analysis_by_admin.get(admin["id"])
    if analysis is None:
        raise HTTPException(
            status_code=404,
            detail="No analysis results available. Upload a CSV file first.",
        )

    csv_content = _build_export_csv(analysis)

    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=incident-analysis-results.csv"
        },
    )


# ---------------------------------------------------------------------------
# Sample CSV helper
# ---------------------------------------------------------------------------

SAMPLE_CSV_PATH = _REPO_ROOT / "data" / "raw" / "incidents-healthcore.csv"


def _run_sample_analysis(admin_id: str) -> AnalysisResponse:
    """Load and analyse the bundled sample CSV, returning an AnalysisResponse."""
    try:
        records = load_records_from_file(str(SAMPLE_CSV_PATH))
    except (FileNotFoundError, PermissionError, csv.Error) as exc:
        raise HTTPException(
            status_code=500,
            detail="Failed to read the sample CSV file. Check server logs for details.",
        ) from exc

    errors_map: dict[str, list] = {}
    for rec in records:
        errs = validate_record(rec)
        if errs:
            errors_map[rec.incident_id] = errs

    validation_errors: list[ValidationError] = []
    for rec in records:
        errs = errors_map.get(rec.incident_id, [])
        if errs:
            validation_errors.append(
                ValidationError(incident_id=rec.incident_id, reason=errs[0])
            )

    metrics = compute_metrics(records, validation_errors)

    sat = metrics.satisfaction
    sat_resp = None
    if sat:
        sat_resp = SatisfactionResponse(
            scored_count=sat.scored_count,
            total_closed=sat.total_closed,
            average_score=sat.average_score,
            score_distribution=sat.score_distribution,
        )

    result = AnalysisResponse(
        total_processed=metrics.total_processed,
        valid_count=metrics.valid_count,
        invalid_count=metrics.invalid_count,
        invalid_breakdown=metrics.invalid_breakdown,
        category_breakdown=metrics.category_breakdown,
        status_breakdown=metrics.status_breakdown,
        country_breakdown=metrics.country_breakdown,
        satisfaction=sat_resp,
        records=_records_to_rows(records),
    )

    _analysis_by_admin[admin_id] = result
    return result


@router.get(
    "/sample",
    response_model=AnalysisResponse,
    summary="Analyse the bundled sample CSV and return results",
)
async def analyse_sample(admin: dict[str, str] = Depends(get_current_admin)) -> AnalysisResponse:
    """
    Analyse the bundled sample CSV file (``data/raw/incidents-healthcore.csv``)
    and return the full analysis summary as JSON. This endpoint requires no
    file upload — it works with the pre-loaded sample data.
    """
    if not SAMPLE_CSV_PATH.exists():
        logger.warning("Sample CSV not found at %s", SAMPLE_CSV_PATH)
        raise HTTPException(
            status_code=404,
            detail="Sample CSV not found. Check server configuration.",
        )
    return _run_sample_analysis(admin["id"])
