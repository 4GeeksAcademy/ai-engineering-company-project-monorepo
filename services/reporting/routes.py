from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException

from services.api.auth.security import get_current_user
from services.celery_app import celery_app, run_weekly_location_pipeline
from services.task_store import register_task, task_belongs_to

from data.pipelines.pipeline import (
    get_latest_pipeline_run,
    get_weekly_location_performance,
)


router = APIRouter(
    prefix="/reporting",
    tags=["reporting"],
    dependencies=[Depends(get_current_user)],
)
tasks_router = APIRouter(tags=["tasks"])


class TaskAccepted(BaseModel):
    task_id: str


class TaskStatus(BaseModel):
    task_id: str
    status: str
    result: object | None = None


class LocationPerformanceResponse(BaseModel):
    location_id: str
    country: str
    total_purchase_cost: float
    total_waste_cost: float
    waste_ratio: float
    stockout_events_count: int
    price_alert_events_count: int
    currency: str


class WeeklyPerformanceResponse(BaseModel):
    week_start: date | None
    locations: list[LocationPerformanceResponse]


class PipelineRunResponse(BaseModel):
    run_id: str
    started_at: datetime
    finished_at: datetime | None
    records_processed: int
    status: str
    errors: list[str]
    week_start: date
    records_extracted: int
    duplicate_count: int
    rejected_count: int
    rows_loaded: int
    trigger: str


@router.get("/weekly-location-performance", response_model=WeeklyPerformanceResponse)
def weekly_performance(week_start: date | None = None):
    if week_start and week_start.weekday() != 0:
        raise HTTPException(
            status_code=422,
            detail="week_start debe ser lunes",
        )

    return get_weekly_location_performance(week_start)


@router.get("/pipeline-runs/latest", response_model=PipelineRunResponse)
def latest_pipeline_run():
    result = get_latest_pipeline_run()

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Todavia no hay ejecuciones",
        )

    return result


@router.post("/pipeline-runs", response_model=TaskAccepted, status_code=202)
def run_pipeline(week_start: date | None = None, current_user=Depends(get_current_user)):
    if week_start and week_start.weekday() != 0:
        raise HTTPException(
            status_code=422,
            detail="week_start debe ser lunes",
        )

    today = datetime.now(timezone.utc).date()
    target_week = week_start or today - timedelta(days=today.weekday() + 7)
    task_id = str(uuid4())
    try:
        register_task(task_id, current_user["id"])
        run_weekly_location_pipeline.apply_async(
            args=[target_week.isoformat(), "api"], task_id=task_id, retry=False,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="No se pudo encolar el pipeline",
        ) from exc
    return {"task_id": task_id}


@tasks_router.get("/tasks/{task_id}", response_model=TaskStatus)
def get_task(task_id: str, current_user=Depends(get_current_user)):
    if not task_belongs_to(task_id, current_user["id"]):
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    try:
        task = celery_app.AsyncResult(task_id)
        status = task.state.lower()
        result = task.result if status == "success" else None
        if status == "failure":
            result = str(task.result)
        return {"task_id": task_id, "status": status, "result": result}
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail="No se pudo consultar la tarea") from exc
