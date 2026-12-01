from datetime import date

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


@router.get("/weekly-location-performance")
def weekly_performance(week_start: date | None = None):
    if week_start and week_start.weekday() != 0:
        raise HTTPException(
            status_code=422,
            detail="week_start debe ser lunes",
        )

    return get_weekly_location_performance(week_start)


@router.get("/pipeline-runs/latest")
def latest_pipeline_run():
    result = get_latest_pipeline_run()

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Todavia no hay ejecuciones",
        )

    return result


@router.post("/pipeline-runs")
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
