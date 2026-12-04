"""HealthCore reporting API backed by data/pipelines."""

from __future__ import annotations

import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text

import database
from auth.dependencies import get_current_user

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from services.queue_tasks import run_reporting_pipeline


router = APIRouter(prefix="/reporting", tags=["reporting"])


def _parse_month(value: str | None) -> date:
    if value is None:
        return date.today().replace(day=1)
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail="month_start must be a valid ISO 8601 date") from exc
    return date(parsed.year, parsed.month, 1)


@router.get("/pipeline-runs/latest")
def latest_pipeline_run(_current_user: dict = Depends(get_current_user)) -> dict[str, Any]:
    engine = database.get_inventory_engine()
    with engine.connect() as connection:
        row = connection.execute(text("""
            SELECT run_id::text, started_at, finished_at, window_start, window_end,
                   status, checkpoint, records_processed, rows_loaded,
                   deduplicated_event_count, trigger_type, error
            FROM reporting.pipeline_runs
            ORDER BY started_at DESC
            LIMIT 1
        """)).mappings().first()
    if row is None:
        raise HTTPException(
            status_code=404, detail="No reporting pipeline run is available")
    result = dict(row)
    for field in ("started_at", "finished_at", "window_start", "window_end"):
        value = result.get(field)
        if value is not None:
            result[field] = value.isoformat()
    return result


@router.post("/pipeline-runs", status_code=status.HTTP_202_ACCEPTED)
def trigger_pipeline_run(
    month_start: str | None = Query(default=None),
    _current_user: dict = Depends(get_current_user),
) -> dict[str, str]:
    month = _parse_month(month_start)
    try:
        task = run_reporting_pipeline.delay(month.isoformat())
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The task queue is currently unavailable",
        ) from exc
    return {"task_id": task.id}


@router.get("/monthly-clinic-supply-performance")
def monthly_clinic_supply_performance(
    month_start: str | None = Query(default=None),
    _current_user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    month = _parse_month(month_start)
    engine = database.get_inventory_engine()
    with engine.connect() as connection:
        if month_start is None:
            latest = connection.execute(text(
                "SELECT max(month_start) FROM reporting.monthly_clinic_supply_performance")).scalar()
            if latest is not None:
                month = latest
        rows = connection.execute(text("""
            SELECT clinic_id, country, total_supply_cost,
                   supply_consumption_count, critical_stockout_count,
                   expiry_risk_count, currency
            FROM reporting.monthly_clinic_supply_performance
            WHERE month_start = :month_start
            ORDER BY clinic_id
        """), {"month_start": month}).mappings().all()

    clinics = []
    for row in rows:
        result = dict(row)
        cost = result.get("total_supply_cost")
        result["total_supply_cost"] = float(
            cost) if isinstance(cost, Decimal) else cost
        clinics.append(result)
    return {"month_start": month.isoformat(), "clinics": clinics}
