import csv
import logging
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    select,
)
from sqlalchemy.exc import IntegrityError


JOB_NAME = "nightly-telemetry-export"
ROOT = Path(__file__).resolve().parents[2]

JOB_RUNS_TABLE = Table(
    "job_runs",
    MetaData(),
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("job_name", String(255), nullable=False),
    Column("target_date", Date, nullable=False),
    Column("status", String(32), nullable=False),
    Column("started_at", DateTime(timezone=True), nullable=False),
    Column("finished_at", DateTime(timezone=True), nullable=True),
    Column("error", Text, nullable=True),
    UniqueConstraint("job_name", "target_date",
                     name="uq_job_runs_job_name_target_date"),
)

Index(
    "idx_job_runs_job_name_target_date",
    JOB_RUNS_TABLE.c.job_name,
    JOB_RUNS_TABLE.c.target_date,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def target_date_from_env(now: datetime | None = None) -> date:
    configured = os.getenv("TARGET_DATE")
    if configured:
        return date.fromisoformat(configured)
    current = now or utc_now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current.astimezone(timezone.utc).date() - timedelta(days=1)


def ensure_job_runs_table(engine: Any) -> None:
    JOB_RUNS_TABLE.create(engine, checkfirst=True)


def claim_job(engine: Any, job_name: str, target_date: date) -> bool:
    ensure_job_runs_table(engine)
    now = utc_now()

    with engine.begin() as connection:
        try:
            row = connection.execute(
                select(JOB_RUNS_TABLE.c.status).where(
                    JOB_RUNS_TABLE.c.job_name == job_name,
                    JOB_RUNS_TABLE.c.target_date == target_date,
                ).with_for_update()
            ).mappings().first()

            if row:
                if row["status"] in {"processing", "completed"}:
                    return False
                connection.execute(
                    JOB_RUNS_TABLE.update().where(
                        JOB_RUNS_TABLE.c.job_name == job_name,
                        JOB_RUNS_TABLE.c.target_date == target_date,
                    ).values(status="pending", started_at=now, finished_at=None, error=None)
                )
                connection.execute(
                    JOB_RUNS_TABLE.update().where(
                        JOB_RUNS_TABLE.c.job_name == job_name,
                        JOB_RUNS_TABLE.c.target_date == target_date,
                    ).values(status="processing", started_at=now, finished_at=None, error=None)
                )
                return True

            connection.execute(JOB_RUNS_TABLE.insert().values(
                job_name=job_name,
                target_date=target_date,
                status="pending",
                started_at=now,
            ))
            connection.execute(
                JOB_RUNS_TABLE.update().where(
                    JOB_RUNS_TABLE.c.job_name == job_name,
                    JOB_RUNS_TABLE.c.target_date == target_date,
                ).values(status="processing", started_at=now, finished_at=None, error=None)
            )
            return True
        except IntegrityError:
            return False


def update_job_status(
    engine: Any,
    job_name: str,
    target_date: date,
    status: str,
    error: str | None = None,
) -> None:
    if status not in {"pending", "processing", "completed", "failed"}:
        raise ValueError(f"Estado de job invalido: {status}")
    ensure_job_runs_table(engine)
    with engine.begin() as connection:
        connection.execute(
            JOB_RUNS_TABLE.update().where(
                JOB_RUNS_TABLE.c.job_name == job_name,
                JOB_RUNS_TABLE.c.target_date == target_date,
            ).values(
                status=status,
                finished_at=utc_now(),
                error=error,
            )
        )


def log_job_status(job_name: str, status: str, target_date: date, detail: str | None = None) -> None:
    logger = logging.getLogger("nightly_export")
    message = f"job={job_name} status={status} target_date={target_date.isoformat()}"
    if detail:
        message += f" detail={detail}"
    logger.info(message)


def export_telemetry_csv(engine: Any, target_date: date, output_dir: Path | None = None) -> Path:
    raw_dir = output_dir or (ROOT / "data" / "raw")
    raw_dir.mkdir(parents=True, exist_ok=True)
    output_file = raw_dir / f"telemetry_{target_date.isoformat()}.csv"

    start = datetime.combine(
        target_date, datetime.min.time(), tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    if engine.dialect.name == "sqlite":
        start_param = start.replace(tzinfo=None).isoformat(" ")
        end_param = end.replace(tzinfo=None).isoformat(" ")
    else:
        start_param = start
        end_param = end

    with engine.connect() as connection:
        rows = connection.execute(
            __import__("sqlalchemy").text("""
                SELECT timestamp, service, event_type, level, value, message, tags
                FROM telemetry_events
                WHERE timestamp >= :start AND timestamp < :end
                ORDER BY timestamp, event_type
            """),
            {"start": start_param, "end": end_param},
        ).mappings().all()

    fieldnames = ["timestamp", "service", "event_type",
                  "level", "value", "message", "tags"]
    with output_file.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            data = dict(row)
            if data.get("tags") is not None and not isinstance(data["tags"], str):
                import json
                data["tags"] = json.dumps(data["tags"], ensure_ascii=False)
            writer.writerow(data)

    return output_file


def run_existing_pipeline(target_date: date, timeout: int = 3600) -> subprocess.CompletedProcess[str]:
    week_start = target_date - timedelta(days=target_date.weekday())
    pipeline = ROOT / "data" / "pipelines" / "pipeline.py"
    command = [sys.executable, str(
        pipeline), "--week-start", week_start.isoformat()]
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=timeout, check=True)


class JobRunner:
    def __init__(self, engine: Any, job_name: str = JOB_NAME):
        self.engine = engine
        self.job_name = job_name

    def claim(self, target_date: date) -> bool:
        return claim_job(self.engine, self.job_name, target_date)

    def complete(self, target_date: date) -> None:
        update_job_status(self.engine, self.job_name, target_date, "completed")

    def fail(self, target_date: date, error: str) -> None:
        update_job_status(self.engine, self.job_name,
                          target_date, "failed", error)


start_job = claim_job


def complete_job(engine: Any, job_name: str, target_date: date) -> None:
    update_job_status(engine, job_name, target_date, "completed")


def fail_job(engine: Any, job_name: str, target_date: date, error: str) -> None:
    update_job_status(engine, job_name, target_date, "failed", error)
