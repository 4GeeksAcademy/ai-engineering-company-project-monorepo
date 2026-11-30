from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import insert
from sqlalchemy.engine import Engine

from data.pipelines.models import pipeline_failure_notifications_table, reporting_metadata
from data.pipelines.db import get_reporting_engine


def notify_failure(
    run_id: UUID,
    flow_name: str,
    window_start: datetime,
    error_details: str,
    engine: Engine | None = None,
) -> None:
    """Insert a failure notification record into `pipeline_failure_notifications`.

    If `engine` is not provided, the default reporting engine is used.
    """
    eng = engine or get_reporting_engine()
    # Ensure the table exists (no‑op if already created)
    reporting_metadata.create_all(eng, checkfirst=True)
    stmt = insert(pipeline_failure_notifications_table).values(
        run_id=run_id,
        flow_name=flow_name,
        window_start=window_start,
        error_details=error_details,
        notified_at=datetime.utcnow(),
    )
    with eng.begin() as conn:
        conn.execute(stmt)
