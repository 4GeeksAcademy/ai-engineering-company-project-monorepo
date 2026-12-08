import sys
import logging
from datetime import date
from types import SimpleNamespace

from sqlalchemy import create_engine, select

from services.celery_app import run_weekly_location_pipeline
from services import task_store


def test_pipeline_task_retries_transient_failures(monkeypatch):
    attempts = []

    def flow(week_start, trigger):
        attempts.append((week_start, trigger))
        if len(attempts) < 3:
            raise RuntimeError("temporary failure")
        return {"status": "Completed"}

    monkeypatch.setitem(
        sys.modules,
        "data.pipelines.pipeline",
        SimpleNamespace(weekly_location_performance_flow=flow),
    )

    result = run_weekly_location_pipeline.apply(args=["2026-11-30", "api"])

    assert result.get() == {"status": "Completed"}
    assert attempts == [(date(2026, 11, 30), "api")] * 3


def test_final_failure_is_saved_to_dlq(monkeypatch, tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="services.celery_app")
    assert run_weekly_location_pipeline.max_retries == 3
    engine = create_engine(f"sqlite:///{tmp_path / 'tasks.db'}")
    task_store.metadata.create_all(engine)
    monkeypatch.setattr(task_store, "get_engine", lambda: engine)
    attempts = []
    delays = []

    def flow(week_start, trigger):
        attempts.append(week_start)
        raise RuntimeError("complete failure message")

    monkeypatch.setitem(
        sys.modules,
        "data.pipelines.pipeline",
        SimpleNamespace(weekly_location_performance_flow=flow),
    )
    original_retry = run_weekly_location_pipeline.retry

    def capture_retry(*args, **kwargs):
        delays.append(kwargs["countdown"])
        return original_retry(*args, **kwargs)

    monkeypatch.setattr(run_weekly_location_pipeline, "retry", capture_retry)
    result = run_weekly_location_pipeline.apply(args=["2026-11-30", "api"])

    assert result.failed()
    assert len(attempts) == 3
    assert delays == [1, 2]
    with engine.connect() as connection:
        row = connection.execute(
            select(task_store.dead_letter_queue)).mappings().one()
    assert row["task_id"] == result.id
    assert row["attempt"] == 3
    assert row["error_message"] == "complete failure message"
    assert row["failed_at"] is not None
    assert f"task_id={result.id} attempt=3 status=failure" in caplog.text
    assert "duration=" in caplog.text
    assert "complete failure message" in caplog.text

    task_store.record_dead_letter(result.id, 3, "complete failure message")
    with engine.connect() as connection:
        assert len(connection.execute(
            select(task_store.dead_letter_queue)).all()) == 1
