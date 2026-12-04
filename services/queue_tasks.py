"""Celery tasks for long-running HealthCore operations."""

from __future__ import annotations

import logging
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any

from celery import Task
from celery.exceptions import MaxRetriesExceededError

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "services" / "api"
for root in (REPO_ROOT, API_ROOT):
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

from sqlalchemy import text

import database
from services.celery_app import app


logger = logging.getLogger("healthcore.tasks")


def record_dead_letter(task_id: str, attempt: int, error_message: str) -> None:
    """Persist a final task failure without including user or patient payloads."""
    engine = database.get_inventory_engine()
    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO task_dead_letters (task_id, attempt, error_message)
                VALUES (:task_id, :attempt, :error_message)
            """),
            {"task_id": task_id, "attempt": attempt,
             "error_message": error_message[:4000]},
        )
    engine.dispose()


class RetryingTask(Task):
    """Retry transient task exceptions three times with exponential delay."""

    max_retries = 3
    retry_backoff = True
    retry_backoff_max = 60
    retry_jitter = False
    acks_late = True

    def on_failure(self, exc: BaseException, task_id: str, args: tuple[Any, ...],
                   kwargs: dict[str, Any], einfo: Any) -> None:
        retries = int(getattr(self.request, "retries", 0))
        attempt = retries + 1
        message = f"{type(exc).__name__}: {exc}"
        duration = time.monotonic() - getattr(self, "_started_at", time.monotonic())
        try:
            record_dead_letter(task_id, attempt, message)
        except Exception:
            logger.exception("task_id=%s attempt=%s DLQ persistence failed",
                             task_id, attempt)
        logger.error(
            "task_id=%s attempt=%s status=failure duration_seconds=%.3f error=%s",
            task_id, attempt, duration, message, exc_info=einfo,
        )
        super().on_failure(exc, task_id, args, kwargs, einfo)


@app.task(bind=True, base=RetryingTask, name="healthcore.run_reporting_pipeline")
def run_reporting_pipeline(self: RetryingTask, month_start: str) -> dict[str, Any]:
    """Run the existing monthly reporting flow from an identifier-only message."""
    started = time.monotonic()
    self._started_at = started
    attempt = int(self.request.retries) + 1
    logger.info("task_id=%s attempt=%s status=started",
                self.request.id, attempt)
    try:
        from data.pipelines.pipeline import monthly_clinic_supply_performance_flow

        month = date.fromisoformat(month_start)
        if month.day != 1:
            raise ValueError("month_start must be the first day of a month")
        result = monthly_clinic_supply_performance_flow(month, "async")
        logger.info("task_id=%s attempt=%s status=success duration_seconds=%.3f",
                    self.request.id, attempt, time.monotonic() - started)
        return result
    except Exception as exc:
        logger.warning(
            "task_id=%s attempt=%s status=retrying duration_seconds=%.3f error=%s",
            self.request.id, attempt, time.monotonic() - started,
            f"{type(exc).__name__}: {exc}",
        )
        try:
            raise self.retry(exc=exc, countdown=min(2 ** (attempt - 1), 60))
        except MaxRetriesExceededError:
            raise exc
