"""Prefect pipeline for the HealthCore monthly clinic supply rollup."""

from __future__ import annotations

import json
import hashlib
import shutil
import subprocess
import os
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
API_ROOT = REPO_ROOT / "services" / "api"
try:
    import pandas as pd
    from dotenv import load_dotenv
    from prefect import flow, task
    from prefect.states import State
    from sqlalchemy import text
    from sqlalchemy.engine import make_url
    from sqlmodel import create_engine
except ModuleNotFoundError:
    if __name__ == "__main__":
        uv = shutil.which("uv")
        if uv:
            env = os.environ.copy()
            env["PREFECT_SERVER_ANALYTICS_ENABLED"] = "false"
            env["DO_NOT_TRACK"] = "1"
            result = subprocess.run(
                [uv, "run", "--project", str(API_ROOT), "python", str(Path(__file__).resolve())], env=env)
            raise SystemExit(result.returncode)
    raise
for path in (REPO_ROOT, API_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

MANDATORY_EVENT_TYPES = (
    "inbound_order_created",
    "outbound_order_created",
    "stock_threshold_triggered",
    "supply_expiry_flagged",
)


def get_pipeline_engine():
    load_dotenv(API_ROOT / ".env", override=False)
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL must be configured before running the reporting pipeline")
    url = make_url(database_url)
    if url.get_backend_name() == "postgresql" and url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg2")
    return create_engine(url.render_as_string(hide_password=False), pool_pre_ping=True)


def utc_month_start(value: date | datetime | str | None) -> date:
    if value is None:
        now = datetime.now(timezone.utc)
        return date(now.year, now.month, 1)
    if isinstance(value, datetime):
        return date(value.year, value.month, 1)
    if isinstance(value, date):
        return date(value.year, value.month, 1)
    parsed = date.fromisoformat(str(value).strip())
    return date(parsed.year, parsed.month, 1)


def next_month(month_start: date) -> date:
    if month_start.month == 12:
        return date(month_start.year + 1, 1, 1)
    return date(month_start.year, month_start.month + 1, 1)


@task(
    retries=3,
    retry_delay_seconds=5,
    # Database connections can fail transiently; three short retries absorb pool or network interruptions.
)
def register_reporting_run_task(
    run_id: str,
    window_start: datetime,
    window_end: datetime,
    trigger_type: str,
) -> None:
    engine = get_pipeline_engine()
    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO reporting.pipeline_runs
                    (run_id, started_at, window_start, window_end, status, checkpoint,
                     records_processed, rows_loaded, deduplicated_event_count, trigger_type)
                VALUES
                    (:run_id, now(), :window_start, :window_end, 'Running', 'extract', 0, 0, 0, :trigger_type)
            """),
            {
                "run_id": run_id,
                "window_start": window_start,
                "window_end": window_end,
                "trigger_type": trigger_type,
            },
        )
    engine.dispose()


@task(
    retries=3,
    retry_delay_seconds=5,
    # Read-only database extraction also uses the network/pool and gets the same bounded retry policy.
)
def extract_telemetry_events_task(
    window_start: datetime,
    window_end: datetime,
) -> list[dict[str, Any]]:
    engine = get_pipeline_engine()
    placeholders = ", ".join(
        f":event_type_{index}" for index in range(len(MANDATORY_EVENT_TYPES)))
    parameters: dict[str, Any] = {"start": window_start, "end": window_end}
    for index, event_type in enumerate(MANDATORY_EVENT_TYPES):
        parameters[f"event_type_{index}"] = event_type

    query = text(f"""
        SELECT id::text AS source_row_id, timestamp, event_type, tags
        FROM telemetry_events
        WHERE timestamp >= :start
          AND timestamp < :end
          AND event_type IN ({placeholders})
        ORDER BY timestamp ASC
    """)
    with engine.connect() as connection:
        rows = connection.execute(query, parameters).mappings().all()
    engine.dispose()
    return [dict(row) for row in rows]


def _cache_key(context, parameters):
    """Reuse a transform for the same source window and source-row content for one hour."""
    window_start = parameters["window_start"].isoformat()
    window_end = parameters["window_end"].isoformat()
    fingerprint = hashlib.sha256(json.dumps(
        parameters["rows"], default=str, sort_keys=True).encode("utf-8")).hexdigest()
    return f"clinic-supply-transform:{window_start}:{window_end}:{fingerprint}"


@task(
    cache_key_fn=_cache_key,
    cache_expiration=timedelta(hours=1),
)
def transform_clinic_month_task(
    rows: list[dict[str, Any]],
    window_start: datetime,
    window_end: datetime,
    source_event_count: int,
) -> list[dict[str, Any]]:
    if not isinstance(rows, list):
        raise TypeError("rows must be a list of telemetry event dictionaries")
    if not isinstance(window_start, (date, datetime)) or not isinstance(window_end, (date, datetime)):
        raise TypeError("window_start and window_end must be dates or datetimes")
    if any(not isinstance(row, dict) for row in rows):
        raise TypeError("every telemetry event must be a dictionary")
    if not rows:
        return []

    frame = pd.DataFrame(rows)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    frame["tags"] = frame["tags"].apply(
        lambda tags: tags if isinstance(tags, dict) else {})

    for field in ("eventId", "clinic_id", "country", "product_category", "department", "total_cost"):
        frame[field] = frame["tags"].apply(
            lambda tags, field=field: tags.get(field))

    frame = frame.drop_duplicates(subset=["eventId"])
    frame = frame.dropna(subset=["clinic_id", "country"])
    frame["clinic_id"] = frame["clinic_id"].astype(str)
    frame["country"] = frame["country"].astype(str).str.upper()
    frame["month_start"] = frame["timestamp"].dt.strftime("%Y-%m-01")

    frame["total_cost"] = pd.to_numeric(
        frame["total_cost"], errors="coerce").fillna(0)
    frame["is_inbound"] = frame["event_type"].eq("inbound_order_created")
    frame["is_consumption"] = frame["event_type"].eq("outbound_order_created")
    frame["is_stockout"] = frame["event_type"].eq("stock_threshold_triggered")
    frame["is_expiry"] = frame["event_type"].eq("supply_expiry_flagged")
    frame["inbound_cost"] = frame["total_cost"].where(frame["is_inbound"], 0)

    result = frame.groupby(["clinic_id", "country", "month_start"], as_index=False).agg(
        total_supply_cost=("inbound_cost", "sum"),
        supply_consumption_count=("is_consumption", "sum"),
        critical_stockout_count=("is_stockout", "sum"),
        expiry_risk_count=("is_expiry", "sum"),
    )

    result["country"] = result["country"].replace({"US": "US", "UK": "UK"})
    result["currency"] = result["country"].map(
        {"US": "USD", "UK": "GBP"}).fillna("")
    result = result[result["currency"] != ""]

    result["total_supply_cost"] = result["total_supply_cost"].apply(
        lambda value: float(value))
    result["month_start"] = result["month_start"].astype(str)
    result["supply_consumption_count"] = result["supply_consumption_count"].astype(
        int)
    result["critical_stockout_count"] = result["critical_stockout_count"].astype(
        int)
    result["expiry_risk_count"] = result["expiry_risk_count"].astype(int)
    return result.to_dict(orient="records")


@task(
    retries=3,
    retry_delay_seconds=5,
    # Loads are external database writes, so retries absorb transient Supabase connection failures.
)
def load_clinic_month_rollup_task(run_id: str, rows: list[dict[str, Any]]) -> int:
    engine = get_pipeline_engine()
    try:
        with engine.begin() as connection:
            connection.execute(text(
                "UPDATE reporting.pipeline_runs SET checkpoint = 'load' WHERE run_id = :run_id"), {"run_id": run_id})
            for row in rows:
                connection.execute(
                    text("""
                        INSERT INTO reporting.monthly_clinic_supply_performance
                            (clinic_id, country, month_start, total_supply_cost,
                             supply_consumption_count, critical_stockout_count,
                             expiry_risk_count, currency, computed_at)
                        VALUES
                            (:clinic_id, :country, :month_start, :total_supply_cost,
                             :supply_consumption_count, :critical_stockout_count,
                             :expiry_risk_count, :currency, now())
                        ON CONFLICT (clinic_id, month_start)
                        DO UPDATE SET
                            country = EXCLUDED.country,
                            total_supply_cost = EXCLUDED.total_supply_cost,
                            supply_consumption_count = EXCLUDED.supply_consumption_count,
                            critical_stockout_count = EXCLUDED.critical_stockout_count,
                            expiry_risk_count = EXCLUDED.expiry_risk_count,
                            currency = EXCLUDED.currency,
                            computed_at = now()
                    """),
                    row,
                )
    finally:
        engine.dispose()
    return len(rows)


@task
def write_optional_eval_snapshot_task(run_id: str, rows: list[dict[str, Any]]) -> str:
    """Write a local evaluation snapshot; failure is non-critical and logged by the flow."""
    output_dir = REPO_ROOT / "data" / "eval"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"monthly-clinic-supply-{run_id}.json"
    output_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return str(output_path)


@task(
    retries=2,
    retry_delay_seconds=3,
)
def finalize_reporting_run_task(
    run_id: str,
    status: str,
    checkpoint: str,
    records_processed: int,
    deduplicated_event_count: int,
    rows_loaded: int,
    error: str | None = None,
) -> None:
    engine = get_pipeline_engine()
    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE reporting.pipeline_runs
                SET finished_at = now(), status = :status, checkpoint = :checkpoint,
                    records_processed = :records_processed,
                    deduplicated_event_count = :deduplicated_event_count,
                    rows_loaded = :rows_loaded, error = :error
                WHERE run_id = :run_id
            """),
            {
                "run_id": run_id,
                "status": status,
                "checkpoint": checkpoint,
                "records_processed": records_processed,
                "deduplicated_event_count": deduplicated_event_count,
                "rows_loaded": rows_loaded,
                "error": error,
            },
        )
    engine.dispose()


@flow(name="extract-monthly-clinic-supply-telemetry")
def extract_monthly_clinic_supply_telemetry_subflow(
    window_start: datetime,
    window_end: datetime,
) -> list[dict[str, Any]]:
    """Extract only the four mandatory supply telemetry event types."""
    return extract_telemetry_events_task(window_start, window_end)


@flow(name="transform-monthly-clinic-supply-kpis")
def transform_monthly_clinic_supply_kpis_subflow(
    rows: list[dict[str, Any]],
    window_start: datetime,
    window_end: datetime,
) -> list[dict[str, Any]]:
    """Transform source events into clinic-month supply KPI rows."""
    return transform_clinic_month_task(
        rows,
        window_start,
        window_end,
        source_event_count=len(rows),
    )


@flow(name="load-monthly-clinic-supply-rollup")
def load_monthly_clinic_supply_rollup_subflow(
    run_id: str,
    rows: list[dict[str, Any]],
) -> int:
    """Load the recomputed clinic-month KPI rollup transactionally."""
    return load_clinic_month_rollup_task(run_id, rows)


@flow(name="save-monthly-clinic-supply-evaluation")
def save_monthly_clinic_supply_evaluation_subflow(
    run_id: str,
    rows: list[dict[str, Any]],
) -> State:
    """Write the optional evaluation snapshot without blocking the main run."""
    return write_optional_eval_snapshot_task(run_id, rows, return_state=True)


@flow(name="monthly-clinic-supply-performance")
def monthly_clinic_supply_performance_flow(
    month_start: date | str | None = None,
    trigger_type: str = "scheduled",
) -> dict[str, Any]:
    month = utc_month_start(month_start)
    window_start = datetime(month.year, month.month,
                            month.day, tzinfo=timezone.utc)
    window_end = datetime(
        next_month(month).year,
        next_month(month).month,
        next_month(month).day,
        tzinfo=timezone.utc,
    )
    run_id = str(uuid.uuid4())

    register_reporting_run_task(run_id, window_start, window_end, trigger_type)
    rows = extract_monthly_clinic_supply_telemetry_subflow(window_start, window_end)
    deduplicated_count = len({row.get("tags", {}).get("eventId")
                               for row in rows if isinstance(row.get("tags"), dict)})
    transformed = transform_monthly_clinic_supply_kpis_subflow(
        rows,
        window_start,
        window_end,
    )

    optional_state: State = save_monthly_clinic_supply_evaluation_subflow(
        run_id,
        transformed,
    )

    try:
        rows_loaded = load_monthly_clinic_supply_rollup_subflow(run_id, transformed)
    except Exception as exc:
        finalize_reporting_run_task(
            run_id,
            "Failed",
            "load",
            len(rows),
            deduplicated_count,
            0,
            str(exc),
        )
        raise

    finalize_reporting_run_task(
        run_id,
        "Completed",
        "load",
        len(rows),
        deduplicated_count,
        rows_loaded,
    )
    return {
        "run_id": run_id,
        "status": "Completed",
        "records_processed": len(rows),
        "rows_loaded": rows_loaded,
        "optional_snapshot_state": optional_state.type if hasattr(optional_state, "type") else str(optional_state),
    }


if __name__ == "__main__":
    report_month = utc_month_start(
        os.getenv("REPORT_MONTH_START") or date.today().isoformat())
    print(json.dumps(monthly_clinic_supply_performance_flow(
        report_month, "cli"), default=str))
