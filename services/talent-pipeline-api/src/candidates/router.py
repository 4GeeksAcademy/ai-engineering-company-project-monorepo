"""
Candidates API router — HTTP layer.

Follows the Layered Architecture pattern:
  API Layer (this file) → Service Layer → Repository Layer → InMemoryDB

HealthCore principle: The API layer is thin — it handles serialisation,
HTTP status codes, and routing. All business logic is delegated to the service.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query

from src.candidates.schemas import (
    CandidateCreate,
    CandidateListResponse,
    CandidatePartialUpdate,
    CandidateResponse,
    CandidateUpdate,
)
from src.candidates.service import CandidatesService

router = APIRouter(prefix="/candidates", tags=["candidates"])


def _get_service() -> CandidatesService:
    """Dependency provider — makes testing with a mock service straightforward."""
    return CandidatesService()


# ── List / search ───────────────────────────────────────────


@router.get("", response_model=CandidateListResponse)
def list_candidates(
    status: Optional[str] = Query(
        None, description="Filter by machine-readable status"),
    stage: Optional[str] = Query(
        None, description="Filter by machine-readable stage"),
    position_id: Optional[int] = Query(
        None, description="Filter by position ID"),
    search: Optional[str] = Query(
        None, description="Search by name or email"),
    service: CandidatesService = Depends(_get_service),
):
    """Retrieve all candidates, with optional filters."""
    items = service.list_candidates(
        status=status, stage=stage, position_id=position_id, search=search
    )
    return CandidateListResponse(
        items=[CandidateResponse(**c) for c in items],
        total=len(items),
    )


# ── Detail ──────────────────────────────────────────────────


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_candidate(
    candidate_id: int,
    service: CandidatesService = Depends(_get_service),
):
    """Retrieve a single candidate by ID."""
    candidate = service.get_candidate(candidate_id)
    return CandidateResponse(**candidate)


# ── Create ──────────────────────────────────────────────────


@router.post("", response_model=CandidateResponse, status_code=201)
def create_candidate(
    body: CandidateCreate,
    service: CandidatesService = Depends(_get_service),
):
    """Register a new candidate (referral or manual entry)."""
    candidate = service.create_candidate(body.model_dump())
    return CandidateResponse(**candidate)


# ── Full update ─────────────────────────────────────────────


@router.put("/{candidate_id}", response_model=CandidateResponse)
def update_candidate(
    candidate_id: int,
    body: CandidateUpdate,
    service: CandidatesService = Depends(_get_service),
):
    """Replace a candidate record entirely."""
    candidate = service.update_candidate(candidate_id, body.model_dump())
    return CandidateResponse(**candidate)


# ── Partial update ──────────────────────────────────────────


@router.patch("/{candidate_id}", response_model=CandidateResponse)
def patch_candidate(
    candidate_id: int,
    body: CandidatePartialUpdate,
    service: CandidatesService = Depends(_get_service),
):
    """Partially update a candidate (only supplied fields are changed)."""
    # Remove None values so the service only processes explicitly supplied fields
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    candidate = service.patch_candidate(candidate_id, updates)
    return CandidateResponse(**candidate)


# ── Delete ──────────────────────────────────────────────────


@router.delete("/{candidate_id}", status_code=204)
def delete_candidate(
    candidate_id: int,
    service: CandidatesService = Depends(_get_service),
):
    """Remove a candidate record."""
    service.delete_candidate(candidate_id)
