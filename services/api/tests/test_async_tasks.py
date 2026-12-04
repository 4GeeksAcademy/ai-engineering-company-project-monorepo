from __future__ import annotations

from types import SimpleNamespace

from main import app
from routes import tasks as task_routes
from services.reporting import reporting
from services import queue_tasks
from conftest import auth_headers, login, register


def test_reporting_endpoint_enqueues_and_returns_202(client, monkeypatch):
    register(client)
    token = login(client)
    captured = {}

    def enqueue(month_start):
        captured["month_start"] = month_start
        return SimpleNamespace(id="task-123")

    monkeypatch.setattr(reporting.run_reporting_pipeline, "delay", enqueue)
    response = client.post(
        "/reporting/pipeline-runs?month_start=2026-12-19",
        headers=auth_headers(token),
    )

    assert response.status_code == 202
    assert response.json() == {"task_id": "task-123"}
    assert captured["month_start"] == "2026-12-01"


def test_task_status_maps_celery_states(client, monkeypatch):
    register(client)
    token = login(client)

    class FakeAsyncResult:
        def __init__(self, task_id, app=None):
            self.state = "SUCCESS"
            self.result = {"run_id": "report-1", "status": "Completed"}

    monkeypatch.setattr(task_routes, "AsyncResult", FakeAsyncResult)
    response = client.get("/tasks/task-123", headers=auth_headers(token))

    assert response.status_code == 200
    assert response.json() == {
        "task_id": "task-123",
        "status": "success",
        "result": {"run_id": "report-1", "status": "Completed"},
    }


def test_task_status_without_result_reports_phase(client, monkeypatch):
    register(client)
    token = login(client)

    class FakeAsyncResult:
        def __init__(self, task_id, app=None):
            self.state = "STARTED"
            self.result = None

    monkeypatch.setattr(task_routes, "AsyncResult", FakeAsyncResult)
    response = client.get("/tasks/task-123", headers=auth_headers(token))

    assert response.json() == {
        "task_id": "task-123", "status": "started", "result": None
    }


def test_task_routes_require_authentication(client):
    assert client.post("/reporting/pipeline-runs").status_code == 401
    assert client.get("/tasks/task-123").status_code == 401


def test_reporting_task_uses_three_exponential_retries():
    task = queue_tasks.run_reporting_pipeline

    assert task.max_retries == 3
    assert task.retry_backoff is True
    assert task.acks_late is True


def test_dead_letter_persists_task_attempt_and_error(monkeypatch):
    captured = {}

    class FakeConnection:
        def execute(self, statement, parameters):
            captured["statement"] = str(statement)
            captured["parameters"] = parameters

    class FakeEngine:
        def begin(self):
            from contextlib import nullcontext
            return nullcontext(FakeConnection())

        def dispose(self):
            captured["disposed"] = True

    monkeypatch.setattr(queue_tasks.database,
                        "get_inventory_engine", FakeEngine)
    queue_tasks.record_dead_letter(
        "task-123", 4, "RuntimeError: example failure")

    assert captured["parameters"] == {
        "task_id": "task-123",
        "attempt": 4,
        "error_message": "RuntimeError: example failure",
    }
    assert "INSERT INTO task_dead_letters" in captured["statement"]
    assert captured["disposed"] is True
