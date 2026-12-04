#!/usr/bin/env python3
"""Independent nightly telemetry export and pipeline trigger."""

from __future__ import annotations

import csv
import json
import logging
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "services" / "api"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from sqlalchemy import text

import database
from services import job_runner


JOB_NAME = "nightly_export"


class JobLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.now(timezone.utc).isoformat()
        status = getattr(record, "status", "running")
        message = record.getMessage()
        return f"timestamp={timestamp} job_name={JOB_NAME} status={status} {message}"


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("healthcore.nightly_export")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JobLogFormatter())
        logger.addHandler(handler)
    return logger


def resolve_target_date() -> date:
    override = os.getenv("TARGET_DATE", "").strip()
    if override:
        try:
            return date.fromisoformat(override)
        except ValueError as exc:
            raise ValueError("TARGET_DATE must use YYYY-MM-DD") from exc
    return datetime.now(timezone.utc).date() - timedelta(days=1)


def utc_day_bounds(target_date: date) -> tuple[datetime, datetime]:
    start = datetime(target_date.year, target_date.month, target_date.day,
                     tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    return start, end


def export_telemetry_csv(target_date: date) -> Path:
    raw_dir = REPO_ROOT / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    output_path = raw_dir / f"telemetry_{target_date.isoformat()}.csv"
    if output_path.exists():
        return output_path

    engine = database.get_inventory_engine()
    start, end = utc_day_bounds(target_date)
    try:
        with engine.connect() as connection:
            rows = connection.execute(
                text("""
                    SELECT id::text, timestamp, service, event_type, level,
                           value, message, tags
                    FROM telemetry_events
                    WHERE timestamp >= :start AND timestamp < :end
                    ORDER BY timestamp ASC, id ASC
                """),
                {"start": start, "end": end},
            ).mappings().all()

        fieldnames = ["id", "timestamp", "service", "event_type", "level",
                      "value", "message", "tags"]
        temporary_path = output_path.with_suffix(".csv.tmp")
        with temporary_path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                record = dict(row)
                record["timestamp"] = record["timestamp"].isoformat()
                if record.get("tags") is not None:
                    record["tags"] = json.dumps(record["tags"], sort_keys=True,
                                                separators=(",", ":"))
                if record.get("value") is not None:
                    record["value"] = str(record["value"])
                writer.writerow(record)
        temporary_path.replace(output_path)
        return output_path
    finally:
        engine.dispose()


def trigger_pipeline(target_date: date) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["REPORT_MONTH_START"] = target_date.isoformat()
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "data" /
                             "pipelines" / "pipeline.py")],
        cwd=REPO_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def run_nightly_export() -> int:
    logger = configure_logging()
    target_date = resolve_target_date()

    if job_runner.has_processing_lock(JOB_NAME):
        logger.info("execution aborted; processing lock already held",
                    extra={"status": "skipped"})
        return 0

    if job_runner.has_completed_for_date(JOB_NAME, target_date):
        logger.info("execution skipped; completed run exists for target date",
                    extra={"status": "completed"})
        return 0

    run_id = job_runner.create_pending(JOB_NAME, target_date)
    if run_id is None:
        logger.info("execution skipped; target date was claimed concurrently",
                    extra={"status": "skipped"})
        return 0

    logger.info("target date execution starting", extra={"status": "pending"})
    job_runner.update_job_run(run_id, "processing")
    logger.info("target date execution entered processing",
                extra={"status": "processing"})

    try:
        csv_path = export_telemetry_csv(target_date)
        logger.info("telemetry CSV ready", extra={"status": "processing"})

        pipeline_result = trigger_pipeline(target_date)
        if pipeline_result.returncode != 0:
            detail = (pipeline_result.stderr or pipeline_result.stdout or
                      "pipeline subprocess exited with a non-zero status")
            raise RuntimeError(detail.strip().splitlines()[-1][:500])

        job_runner.update_job_run(run_id, "completed")
        logger.info("CSV export and pipeline completed",
                    extra={"status": "completed"})
        return 0
    except Exception as exc:
        message = f"{type(exc).__name__}: {str(exc).strip()[:500]}"
        job_runner.update_job_run(run_id, "failed", message)
        logger.error("execution failed: %s", message,
                     extra={"status": "failed"})
        raise


if __name__ == "__main__":
    raise SystemExit(run_nightly_export())
