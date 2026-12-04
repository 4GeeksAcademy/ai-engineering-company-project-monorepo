"""Positions API router — HTTP layer."""

from typing import Optional

from fastapi import APIRouter, Depends, Query

from src.common.auth import get_current_user, get_optional_user
from src.positions.schemas import (
    PositionCreate,
    PositionPartialUpdate,
    PositionResponse,
    PositionUpdate,
)
from src.positions.service import PositionsService

router = APIRouter(prefix="/positions", tags=["positions"])


def _get_service() -> PositionsService:
    """Dependency provider."""
    return PositionsService()


@router.get("", response_model=list[PositionResponse])
def list_positions(
    active_only: Optional[bool] = Query(
        False, description="Only return active positions"
    ),
    service: PositionsService = Depends(_get_service),
    current_user: dict | None = Depends(get_optional_user),
):
    """Retrieve all positions, with optional filter for active only."""
    return service.list_positions(active_only=active_only)


@router.get("/{position_id}", response_model=PositionResponse)
def get_position(
    position_id: int,
    service: PositionsService = Depends(_get_service),
    current_user: dict | None = Depends(get_optional_user),
):
    """Retrieve a single position by ID."""
    return service.get_position(position_id)


@router.post("", response_model=PositionResponse, status_code=201)
def create_position(
    body: PositionCreate,
    service: PositionsService = Depends(_get_service),
    current_user: dict = Depends(get_current_user),
):
    """Create a new position (auth required)."""
    return service.create_position(
        title=body.title,
        department=body.department,
        description=body.description,
    )


@router.put("/{position_id}", response_model=PositionResponse)
def update_position(
    position_id: int,
    body: PositionUpdate,
    service: PositionsService = Depends(_get_service),
    current_user: dict = Depends(get_current_user),
):
    """Replace a position record entirely (auth required)."""
    return service.update_position(position_id, body.model_dump())


@router.patch("/{position_id}", response_model=PositionResponse)
def patch_position(
    position_id: int,
    body: PositionPartialUpdate,
    service: PositionsService = Depends(_get_service),
    current_user: dict = Depends(get_current_user),
):
    """Partially update a position (auth required)."""
    return service.patch_position(position_id, body.model_dump(exclude_unset=True))


@router.delete("/{position_id}", status_code=204)
def delete_position(
    position_id: int,
    service: PositionsService = Depends(_get_service),
    current_user: dict = Depends(get_current_user),
):
    """Delete a position (auth required)."""
    service.delete_position(position_id)
