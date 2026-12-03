from datetime import date, datetime
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException

from services.api.auth.security import get_current_user

from data.pipelines.pipeline import (
    get_latest_pipeline_run,
    get_weekly_location_performance,
    weekly_location_performance_flow,
)


router = APIRouter(
    prefix="/reporting",
    tags=["reporting"],
    dependencies=[Depends(get_current_user)],
)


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


@router.post("/pipeline-runs", response_model=PipelineRunResponse)
def run_pipeline(week_start: date | None = None):
    if week_start and week_start.weekday() != 0:
        raise HTTPException(
            status_code=422,
            detail="week_start debe ser lunes",
        )

    try:
        return weekly_location_performance_flow(
            week_start=week_start,
            trigger="api",
        )

    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="El pipeline no pudo completar la ejecucion",
        ) from exc
