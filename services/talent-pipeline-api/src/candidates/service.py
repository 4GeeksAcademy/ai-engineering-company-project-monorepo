"""
Candidates service — business-logic layer.

Centralises all candidate business rules, including:
- Status and stage transition validation.
- Data integrity checks before writes.
- Coordination with the Notes domain on cascading deletes (future).

HealthCore principle: Business rules live here, not in the API layer
or the frontend. This prevents the spreadsheet-style data corruption
that Diane Foster's team experienced.
"""

from typing import Any

from src.candidates.repository import CandidatesRepository
from src.common.exceptions import (
    NotFoundError,
    StageTransitionError,
    StatusTransitionError,
)
from src.recruitment.models import (
    CandidateStage,
    CandidateStatus,
    is_valid_stage_transition,
    is_valid_status_transition,
)


class CandidatesService:
    """Business-logic service for candidate operations."""

    def __init__(self, repository: CandidatesRepository | None = None) -> None:
        self._repo = repository or CandidatesRepository()

    # ── Queries ─────────────────────────────────────────────

    def get_candidate(self, candidate_id: int) -> dict[str, Any]:
        """Return a candidate or raise ``NotFoundError``."""
        candidate = self._repo.get_by_id(candidate_id)
        if candidate is None:
            raise NotFoundError("Candidate", candidate_id)
        return candidate

    def list_candidates(
        self,
        *,
        status: str | None = None,
        stage: str | None = None,
        position_id: int | None = None,
        search: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Return candidates, optionally filtered by status, stage, position, or
        a free-text search on name/email/position.
        """
        results = self._repo.list_all()

        if status:
            results = [c for c in results if c.get("status") == status]
        if stage:
            results = [c for c in results if c.get("stage") == stage]
        if position_id is not None:
            results = [c for c in results if c.get(
                "position_id") == position_id]
        if search:
            q = search.lower()
            results = [
                c
                for c in results
                if q in c.get("name", "").lower()
                or q in c.get("email", "").lower()
            ]

        return results

    # ── Commands ────────────────────────────────────────────

    def create_candidate(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create a new candidate with validated defaults."""
        record = {
            "name": data["name"],
            "email": data["email"],
            "position_id": data.get("position_id"),
            "phone": data.get("phone", ""),
            "referral_source": data.get("referral_source", ""),
            "status": CandidateStatus.RECEIVED.value,
            "stage": CandidateStage.PENDING.value,
        }
        return self._repo.create(record)

    def update_candidate(self, candidate_id: int, data: dict[str, Any]) -> dict[str, Any]:
        """Full replacement update. Status and stage are validated."""
        existing = self.get_candidate(candidate_id)

        new_status = data.get("status", existing["status"])
        new_stage = data.get("stage", existing["stage"])

        self._validate_transitions(existing, new_status, new_stage)

        record = {
            "name": data.get("name", existing["name"]),
            "email": data.get("email", existing["email"]),
            "position_id": data.get("position_id", existing.get("position_id")),
            "phone": data.get("phone", existing.get("phone", "")),
            "referral_source": data.get("referral_source", existing.get("referral_source", "")),
            "status": new_status,
            "stage": new_stage,
        }
        result = self._repo.update(candidate_id, record)
        if result is None:
            raise NotFoundError("Candidate", candidate_id)
        return result

    def patch_candidate(self, candidate_id: int, updates: dict[str, Any]) -> dict[str, Any]:
        """Partial update — only supplied fields are changed."""
        existing = self.get_candidate(candidate_id)

        new_status = updates.get("status", existing["status"])
        new_stage = updates.get("stage", existing["stage"])

        # Only validate if the caller actually supplied a new value
        if "status" in updates:
            self._validate_status_transition(existing["status"], new_status)
        if "stage" in updates:
            self._validate_stage_transition(existing["stage"], new_stage)

        result = self._repo.partial_update(candidate_id, updates)
        if result is None:
            raise NotFoundError("Candidate", candidate_id)
        return result

    def delete_candidate(self, candidate_id: int) -> None:
        """Delete a candidate. Raises ``NotFoundError`` if missing."""
        if not self._repo.delete(candidate_id):
            raise NotFoundError("Candidate", candidate_id)

    # ── Internal helpers ────────────────────────────────────

    @staticmethod
    def _validate_transitions(
        existing: dict[str, Any],
        new_status: str,
        new_stage: str,
    ) -> None:
        """Validate both status and stage transitions in one pass."""
        CandidatesService._validate_status_transition(
            existing["status"], new_status)
        CandidatesService._validate_stage_transition(
            existing["stage"], new_stage)

    @staticmethod
    def _validate_status_transition(current_status: str, new_status: str) -> None:
        # No-op (same value) is always allowed
        if current_status == new_status:
            return
        current = CandidateStatus(current_status)
        next_ = CandidateStatus(new_status)
        if not is_valid_status_transition(current, next_):
            raise StatusTransitionError(current_status, new_status)

    @staticmethod
    def _validate_stage_transition(current_stage: str, new_stage: str) -> None:
        # No-op (same value) is always allowed
        if current_stage == new_stage:
            return
        current = CandidateStage(current_stage)
        next_ = CandidateStage(new_stage)
        if not is_valid_stage_transition(current, next_):
            raise StageTransitionError(current_stage, new_stage)
