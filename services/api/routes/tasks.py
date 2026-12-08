"""Authenticated task submission and status endpoints for Celery jobs."""

from __future__ import annotations

from typing import Any

from celery.result import AsyncResult
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from auth.dependencies import get_current_user
from services.celery_app import app as celery_app
from services.queue_tasks import run_reporting_pipeline
from services.reporting.reporting import _parse_month

router = APIRouter(prefix="/tasks", tags=["tasks"])


class TaskAccepted(BaseModel):
    task_id: str


class TaskStatus(BaseModel):
    task_id: str
    status: str
    result: Any | None = None


@router.post(
    "/reporting-pipeline",
    response_model=TaskAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
def enqueue_reporting_pipeline(
    month_start: str | None = Query(default=None),
    _current_user: dict = Depends(get_current_user),
) -> TaskAccepted:
    """Enqueue a monthly aggregate report using only the month identifier."""
    month = _parse_month(month_start).isoformat()
    try:
        result = run_reporting_pipeline.delay(month)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The task queue is currently unavailable",
        ) from exc
    return TaskAccepted(task_id=result.id)


@router.get("/{task_id}", response_model=TaskStatus)
def get_task_status(
    task_id: str,
    _current_user: dict = Depends(get_current_user),
) -> TaskStatus:
    """Return the current Celery state and any completed result."""
    result = AsyncResult(task_id, app=celery_app)
    celery_state = result.state
    state_map = {
        "PENDING": "pending",
        "RECEIVED": "pending",
        "STARTED": "started",
        "RETRY": "started",
        "SUCCESS": "success",
        "FAILURE": "failure",
    }
    task_status = state_map.get(celery_state, "pending")
    task_result = result.result if task_status in {
        "success", "failure"} else None
    if task_status == "failure" and isinstance(task_result, BaseException):
        task_result = f"{type(task_result).__name__}: {task_result}"
    return TaskStatus(task_id=task_id, status=task_status, result=task_result)
