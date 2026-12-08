import os
import logging
import time
from datetime import date

from celery import Celery


REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")


def result_backend_url(redis_url: str) -> str:
    if redis_url.endswith("/0"):
        return redis_url[:-1] + "1"
    return redis_url


celery_app = Celery(
    "brasaland",
    broker=REDIS_URL,
    backend=result_backend_url(REDIS_URL),
)

celery_app.conf.update(
    task_track_started=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_soft_time_limit=300,
    task_time_limit=600,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": 3600},
    result_expires=86400,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

celery = celery_app
MAX_CONSECUTIVE_FAILURES = 3


@celery_app.task(bind=True, name="tasks.run_weekly_location_pipeline", max_retries=3)
def run_weekly_location_pipeline(self, week_start=None, trigger="async"):
    """Execute the existing weekly pipeline outside the API process."""
    started = time.monotonic()
    attempt = self.request.retries + 1
    logger = logging.getLogger(__name__)
    logger.info("task_id=%s attempt=%s status=started duration=0 error=",
                self.request.id, attempt)
    try:
        from data.pipelines.pipeline import weekly_location_performance_flow

        parsed_week = date.fromisoformat(week_start) if week_start else None
        result = weekly_location_performance_flow(
            week_start=parsed_week, trigger=trigger)
    except Exception as exc:
        status = "failure" if attempt >= MAX_CONSECUTIVE_FAILURES else "retry"
        logger.exception(
            "task_id=%s attempt=%s status=%s duration=%.3f error=%s",
            self.request.id, attempt, status, time.monotonic() - started, exc,
        )
        if status == "failure":
            from services.task_store import record_dead_letter

            record_dead_letter(self.request.id, attempt, str(exc))
            raise
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)

    logger.info(
        "task_id=%s attempt=%s status=success duration=%.3f error=",
        self.request.id, attempt, time.monotonic() - started,
    )
    return result
