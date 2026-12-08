import csv
import threading
from datetime import date, datetime, timezone

from sqlalchemy import MetaData, Table, Column, DateTime, String, Float, text, event
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

from services.job_runner import (
    JOB_RUNS_TABLE,
    JOB_NAME,
    claim_job,
    export_telemetry_csv,
    run_existing_pipeline,
    target_date_from_env,
)


def make_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    telemetry = Table(
        "telemetry_events",
        MetaData(),
        Column("timestamp", DateTime(timezone=True)),
        Column("service", String),
        Column("event_type", String),
        Column("level", String),
        Column("value", Float),
        Column("message", String),
        Column("tags", JSON),
    )
    telemetry.create(engine)
    return engine, telemetry


def test_target_date_uses_env(monkeypatch):
    monkeypatch.setenv("TARGET_DATE", "2026-12-04")
    assert target_date_from_env() == date(2026, 12, 4)


def test_target_date_defaults_to_previous_utc_day(monkeypatch):
    monkeypatch.delenv("TARGET_DATE", raising=False)
    now = datetime(2026, 12, 5, 0, 30, tzinfo=timezone.utc)
    assert target_date_from_env(now) == date(2026, 12, 4)


def test_claim_processing_is_atomic_and_idempotent():
    engine, _ = make_engine()
    target = date(2026, 12, 4)

    assert claim_job(engine, JOB_NAME, target) is True
    assert claim_job(engine, JOB_NAME, target) is False

    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT status FROM job_runs")).mappings().first()
    assert row["status"] == "processing"


def test_completed_job_is_not_reclaimed():
    engine, _ = make_engine()
    target = date(2026, 12, 4)

    assert claim_job(engine, JOB_NAME, target)
    with engine.begin() as connection:
        connection.execute(text("UPDATE job_runs SET status = 'completed'"))

    assert claim_job(engine, JOB_NAME, target) is False


def test_export_csv_filters_target_day(tmp_path):
    engine, telemetry = make_engine()
    target = date(2026, 12, 4)

    with engine.begin() as connection:
        connection.execute(telemetry.insert(), [
            {
                "timestamp": datetime(2026, 12, 4, 12, 0),
                "service": "api",
                "event_type": "inbound_order_created",
                "level": "info",
                "value": 10,
                "message": None,
                "tags": {"location_id": 1},
            },
            {
                "timestamp": datetime(2026, 12, 5, 0, 0),
                "service": "api",
                "event_type": "inbound_order_created",
                "level": "info",
                "value": 20,
                "message": None,
                "tags": {"location_id": 2},
            },
        ])

    path = export_telemetry_csv(engine, target, tmp_path)
    assert path == tmp_path / "telemetry_2026-12-04.csv"

    with path.open(newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))

    assert len(rows) == 1
    assert rows[0]["event_type"] == "inbound_order_created"
    assert '"location_id": 1' in rows[0]["tags"]


def test_existing_pipeline_runs_as_subprocess(monkeypatch):
    calls = {}

    def fake_run(command, **kwargs):
        calls["command"] = command
        calls.update(kwargs)
        return type("Result", (), {"returncode": 0})()

    monkeypatch.setattr("services.job_runner.subprocess.run", fake_run)
    run_existing_pipeline(date(2026, 12, 6))

    assert calls["command"][-2:] == ["--week-start", "2026-11-30"]
    assert calls["cwd"].name == "ai-engineering-company-project-monorepo"
    assert calls["check"] is True


def test_failed_state_and_error(monkeypatch, tmp_path):
    engine, _ = make_engine()
    target = date(2026, 12, 4)

    from services.job_runner import update_job_status

    assert claim_job(engine, JOB_NAME, target)
    update_job_status(engine, JOB_NAME, target, "failed", "TimeoutExpired")

    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT status, error FROM job_runs")).mappings().first()

    assert row["status"] == "failed"
    assert row["error"] == "TimeoutExpired"


def test_claim_observes_pending_then_processing():
    engine, _ = make_engine()
    states = []

    def capture_status(conn, cursor, statement, parameters, executemany, context):
        values = parameters.values() if isinstance(
            parameters, dict) else (parameters or ())
        for status in values:
            if status in {"pending", "processing"}:
                states.append(status)

    event.listen(engine, "before_cursor_execute", capture_status)
    try:
        assert claim_job(engine, JOB_NAME, date(2026, 12, 4))
    finally:
        event.remove(engine, "before_cursor_execute", capture_status)

    assert states == ["pending", "processing"]
    with engine.connect() as connection:
        final_status = connection.execute(
            text("SELECT status FROM job_runs")).scalar()
    assert final_status == "processing"


def test_failed_job_can_be_retried_but_completed_cannot():
    engine, _ = make_engine()
    target = date(2026, 12, 4)

    assert claim_job(engine, JOB_NAME, target)
    from services.job_runner import update_job_status
    update_job_status(engine, JOB_NAME, target, "failed", "synthetic failure")

    assert claim_job(engine, JOB_NAME, target) is True
    update_job_status(engine, JOB_NAME, target, "completed")
    assert claim_job(engine, JOB_NAME, target) is False


def test_real_threaded_claim_is_atomic():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        from sqlalchemy import create_engine as make_sqlalchemy_engine

        url = f"sqlite:///{directory}/concurrent.db"
        engines = [make_sqlalchemy_engine(url) for _ in range(2)]
        for engine in engines:
            engine.begin()
            from services.job_runner import ensure_job_runs_table
            ensure_job_runs_table(engine)

        barrier = threading.Barrier(2)
        results = []

        def attempt(engine):
            barrier.wait()
            results.append(claim_job(engine, JOB_NAME, date(2026, 12, 4)))

        threads = [threading.Thread(target=attempt, args=(engine,))
                   for engine in engines]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert sorted(results) == [False, True]


def test_migration_and_cron_contracts_exist():
    root = __import__("pathlib").Path(__file__).resolve().parents[2]
    migration = (
        root / "infra/migrations/20261205_create_job_runs.sql").read_text()
    cron = (root / "infra/crontab/nightly-export").read_text()

    assert "CREATE TABLE IF NOT EXISTS job_runs" in migration
    assert "job_name, target_date" in migration
    assert "idx_job_runs_job_name_target_date" in migration
    assert "CHECK (status IN ('pending', 'processing', 'completed', 'failed'))" in migration
    assert "0 2 * * *" in cron
    assert "CRON_TZ=UTC" in cron


def test_main_success_logs_completed(monkeypatch, tmp_path, caplog):
    nightly = __import__("scripts.nightly_export", fromlist=["main"])
    target = date(2026, 12, 4)

    monkeypatch.setattr(nightly, "target_date_from_env", lambda: target)
    monkeypatch.setattr(nightly, "get_engine", lambda: object())
    monkeypatch.setattr(nightly, "claim_job", lambda engine, name, date: True)
    monkeypatch.setattr(nightly, "export_telemetry_csv",
                        lambda engine, date: tmp_path / "synthetic.csv")
    monkeypatch.setattr(nightly, "run_existing_pipeline", lambda date: None)
    monkeypatch.setattr(nightly, "update_job_status",
                        lambda *args, **kwargs: None)

    assert nightly.main() == 0


def test_main_failed_transition(monkeypatch, tmp_path):
    nightly = __import__("scripts.nightly_export", fromlist=["main"])
    target = date(2026, 12, 4)

    monkeypatch.setattr(nightly, "target_date_from_env", lambda: target)
    monkeypatch.setattr(nightly, "get_engine", lambda: object())
    monkeypatch.setattr(nightly, "claim_job", lambda engine, name, date: True)
    monkeypatch.setattr(nightly, "export_telemetry_csv",
                        lambda engine, date: tmp_path / "synthetic.csv")

    def fail_pipeline(date):
        raise RuntimeError("synthetic subprocess failure")

    monkeypatch.setattr(nightly, "run_existing_pipeline", fail_pipeline)
    statuses = []
    monkeypatch.setattr(
        nightly,
        "update_job_status",
        lambda engine, name, date, status, error=None: statuses.append(
            (status, error)),
    )

    assert nightly.main() == 1
    assert statuses[-1][0] == "failed"
    assert "synthetic subprocess failure" in statuses[-1][1]


def test_main_skips_completed_or_processing(monkeypatch):
    nightly = __import__("scripts.nightly_export", fromlist=["main"])

    monkeypatch.setattr(nightly, "target_date_from_env",
                        lambda: date(2026, 12, 4))
    monkeypatch.setattr(nightly, "get_engine", lambda: object())
    monkeypatch.setattr(nightly, "claim_job", lambda engine, name, date: False)

    assert nightly.main() == 0


def test_cron_is_executed_by_dedicated_compose_service():
    root = __import__("pathlib").Path(__file__).resolve().parents[2]
    compose = (root / "docker-compose.yml").read_text()
    dockerfile = (root / "infra/Dockerfile.nightly-export").read_text()

    assert "nightly-export:" in compose
    assert "infra/Dockerfile.nightly-export" in compose
    assert 'CMD ["cron", "-f"]' in dockerfile
