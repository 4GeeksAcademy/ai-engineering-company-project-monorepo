from types import SimpleNamespace
from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from services import task_store
from services.api.auth.security import get_current_user
from services.reporting import routes


@pytest.fixture
def client(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'tasks.db'}")
    task_store.metadata.create_all(engine)
    monkeypatch.setattr(task_store, "get_engine", lambda: engine)
    app = FastAPI()
    app.include_router(routes.router)
    app.include_router(routes.tasks_router)
    app.dependency_overrides[get_current_user] = lambda: {"id": 1}
    with TestClient(app) as test_client:
        yield test_client, app
    engine.dispose()


def test_submit_pipeline_returns_accepted_and_lightweight_arguments(client, monkeypatch):
    calls = []
    monkeypatch.setattr(routes.run_weekly_location_pipeline,
                        "apply_async", lambda **kwargs: calls.append(kwargs))
    response = client[0].post("/reporting/pipeline-runs?week_start=2026-11-30")
    assert response.status_code == 202
    task_id = response.json()["task_id"]
    assert calls == [{"args": ["2026-11-30", "api"],
                      "task_id": task_id, "retry": False}]
    assert task_store.task_belongs_to(task_id, 1)


def test_submit_without_week_freezes_previous_utc_week(client, monkeypatch):
    calls = []

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 5, tzinfo=timezone.utc)

    monkeypatch.setattr(routes, "datetime", FixedDateTime)
    monkeypatch.setattr(routes.run_weekly_location_pipeline,
                        "apply_async", lambda **kwargs: calls.append(kwargs))
    assert client[0].post("/reporting/pipeline-runs").status_code == 202
    assert calls[0]["args"] == ["2026-11-23", "api"]


def test_submit_rejects_non_monday_and_unauthenticated(client):
    assert client[0].post(
        "/reporting/pipeline-runs?week_start=2026-12-01").status_code == 422
    client[1].dependency_overrides.clear()
    assert client[0].post("/reporting/pipeline-runs").status_code == 401
    assert client[0].get("/tasks/unknown").status_code == 401


@pytest.mark.parametrize("state,value,expected", [
    ("PENDING", None, None),
    ("STARTED", {"worker": "worker"}, None),
    ("SUCCESS", {"week_start": "2026-11-30"}, {"week_start": "2026-11-30"}),
    ("FAILURE", RuntimeError("failed"), "failed"),
    ("RETRY", RuntimeError("retrying"), None),
])
def test_task_status_is_owned_and_uses_celery_state(client, monkeypatch, state, value, expected):
    task_store.register_task("task-1", 1)
    monkeypatch.setattr(routes.celery_app, "AsyncResult",
                        lambda task_id: SimpleNamespace(state=state, result=value))
    response = client[0].get("/tasks/task-1")
    assert response.status_code == 200
    assert response.json() == {"task_id": "task-1",
                               "status": state.lower(), "result": expected}
    client[1].dependency_overrides[get_current_user] = lambda: {"id": 2}
    assert client[0].get("/tasks/task-1").status_code == 404
    assert client[0].get("/tasks/unknown").status_code == 404


def test_broker_failure_is_reported(client, monkeypatch):
    def fail(**kwargs):
        raise ConnectionError("broker unavailable")

    monkeypatch.setattr(routes.run_weekly_location_pipeline,
                        "apply_async", fail)
    assert client[0].post(
        "/reporting/pipeline-runs?week_start=2026-11-30").status_code == 503
