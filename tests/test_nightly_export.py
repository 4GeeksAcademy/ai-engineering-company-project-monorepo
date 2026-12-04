from datetime import date
from types import SimpleNamespace

import pytest

from scripts import nightly_export


def test_resolve_target_date_defaults_to_previous_utc_day(monkeypatch):
    monkeypatch.delenv("TARGET_DATE", raising=False)

    target = nightly_export.resolve_target_date()

    assert target < nightly_export.datetime.now(
        nightly_export.timezone.utc).date()


def test_resolve_target_date_honors_target_date_override(monkeypatch):
    monkeypatch.setenv("TARGET_DATE", "2026-12-02")

    assert nightly_export.resolve_target_date() == date(2026, 12, 2)


def test_invalid_target_date_override_is_rejected(monkeypatch):
    monkeypatch.setenv("TARGET_DATE", "12-02-2026")

    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        nightly_export.resolve_target_date()


def test_completed_target_date_is_skipped(monkeypatch):
    monkeypatch.setenv("TARGET_DATE", "2026-12-02")
    monkeypatch.setattr(nightly_export.job_runner,
                        "has_processing_lock", lambda _job: False)
    monkeypatch.setattr(nightly_export.job_runner,
                        "has_completed_for_date", lambda _job, _date: True)
    monkeypatch.setattr(nightly_export, "export_telemetry_csv",
                        lambda _date: pytest.fail("CSV export must be skipped"))
    monkeypatch.setattr(nightly_export, "trigger_pipeline",
                        lambda _date: pytest.fail("pipeline must be skipped"))

    assert nightly_export.run_nightly_export() == 0


def test_processing_lock_aborts_silently(monkeypatch):
    monkeypatch.setattr(nightly_export.job_runner,
                        "has_processing_lock", lambda _job: True)
    monkeypatch.setattr(nightly_export.job_runner, "has_completed_for_date",
                        lambda *_args: pytest.fail("completed check should not run"))

    assert nightly_export.run_nightly_export() == 0


def test_success_updates_processing_then_completed(monkeypatch, tmp_path):
    monkeypatch.setenv("TARGET_DATE", "2026-12-02")
    monkeypatch.setattr(nightly_export.job_runner,
                        "has_processing_lock", lambda _job: False)
    monkeypatch.setattr(nightly_export.job_runner,
                        "has_completed_for_date", lambda *_args: False)
    monkeypatch.setattr(nightly_export.job_runner,
                        "create_pending", lambda *_args: "run-1")
    statuses = []
    monkeypatch.setattr(nightly_export.job_runner, "update_job_run",
                        lambda run_id, status, error_message=None: statuses.append((run_id, status, error_message)))
    monkeypatch.setattr(nightly_export, "export_telemetry_csv",
                        lambda _date: tmp_path / "telemetry.csv")
    monkeypatch.setattr(nightly_export, "trigger_pipeline",
                        lambda _date: SimpleNamespace(returncode=0, stdout="completed", stderr=""))

    assert nightly_export.run_nightly_export() == 0
    assert statuses == [
        ("run-1", "processing", None),
        ("run-1", "completed", None),
    ]


def test_pipeline_failure_updates_failed_and_reraises(monkeypatch, tmp_path):
    monkeypatch.setenv("TARGET_DATE", "2026-12-02")
    monkeypatch.setattr(nightly_export.job_runner,
                        "has_processing_lock", lambda _job: False)
    monkeypatch.setattr(nightly_export.job_runner,
                        "has_completed_for_date", lambda *_args: False)
    monkeypatch.setattr(nightly_export.job_runner,
                        "create_pending", lambda *_args: "run-2")
    statuses = []
    monkeypatch.setattr(nightly_export.job_runner, "update_job_run",
                        lambda run_id, status, error_message=None: statuses.append((run_id, status, error_message)))
    monkeypatch.setattr(nightly_export, "export_telemetry_csv",
                        lambda _date: tmp_path / "telemetry.csv")
    monkeypatch.setattr(nightly_export, "trigger_pipeline",
                        lambda _date: SimpleNamespace(returncode=1, stdout="", stderr="pipeline failed"))

    with pytest.raises(RuntimeError, match="pipeline failed"):
        nightly_export.run_nightly_export()

    assert statuses[0] == ("run-2", "processing", None)
    assert statuses[1][0:2] == ("run-2", "failed")
    assert "pipeline failed" in statuses[1][2]
