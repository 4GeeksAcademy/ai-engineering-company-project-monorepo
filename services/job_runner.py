"""Status control for independent HealthCore background jobs."""

from __future__ import annotations

import logging
import sys
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import text

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "services" / "api"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

import database


logger = logging.getLogger("healthcore.job_runner")


def get_job_engine():
    return database.get_inventory_engine()


def has_processing_lock(job_name: str) -> bool:
    engine = get_job_engine()
    try:
        with engine.connect() as connection:
            row = connection.execute(
                text(
                    "SELECT 1 FROM job_runs WHERE job_name = :job_name AND status = 'processing' LIMIT 1"),
                {"job_name": job_name},
            ).first()
        return row is not None
    finally:
        engine.dispose()


def has_completed_for_date(job_name: str, target_date: date) -> bool:
    engine = get_job_engine()
    try:
        with engine.connect() as connection:
            row = connection.execute(
                text("SELECT 1 FROM job_runs WHERE job_name = :job_name AND target_date = :target_date AND status = 'completed' LIMIT 1"),
                {"job_name": job_name, "target_date": target_date},
            ).first()
        return row is not None
    finally:
        engine.dispose()


def create_pending(job_name: str, target_date: date) -> str | None:
    engine = get_job_engine()
    try:
        with engine.begin() as connection:
            row = connection.execute(
                text("""
                    INSERT INTO job_runs (job_name, target_date, status, created_at)
                    VALUES (:job_name, :target_date, 'pending', now())
                    ON CONFLICT (job_name, target_date) DO NOTHING
                    RETURNING id::text
                """),
                {"job_name": job_name, "target_date": target_date},
            ).first()
        return row[0] if row else None
    finally:
        engine.dispose()


def update_job_run(run_id: str, status: str, error_message: str | None = None) -> None:
    if status not in {"pending", "processing", "completed", "failed"}:
        raise ValueError("invalid job run status")
    engine = get_job_engine()
    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    UPDATE job_runs
                    SET status = :status,
                        started_at = CASE WHEN :status = 'processing' AND started_at IS NULL THEN now() ELSE started_at END,
                        finished_at = CASE WHEN :status IN ('completed', 'failed') THEN now() ELSE finished_at END,
                        error_message = :error_message
                    WHERE id = :run_id
                """),
                {"status": status, "error_message": error_message, "run_id": run_id},
            )
    finally:
        engine.dispose()


def get_job_run(run_id: str) -> dict[str, Any] | None:
    engine = get_job_engine()
    try:
        with engine.connect() as connection:
            row = connection.execute(
                text("""
                    SELECT id::text, job_name, target_date, status, started_at,
                           finished_at, error_message, created_at
                    FROM job_runs WHERE id = :run_id
                """),
                {"run_id": run_id},
            ).mappings().first()
        return dict(row) if row else None
    finally:
        engine.dispose()
