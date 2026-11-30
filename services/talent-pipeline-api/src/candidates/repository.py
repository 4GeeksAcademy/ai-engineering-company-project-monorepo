"""
Candidates repository — data-access layer.

Isolates all candidate-storage concerns behind a minimal interface.
The rest of the application never touches the database directly.
"""

from typing import Any

from src.common.database import InMemoryDB, get_db

TABLE = "candidates"


class CandidatesRepository:
    """Repository for candidate records."""

    def __init__(self, db: InMemoryDB | None = None) -> None:
        self._db = db or get_db()

    def create(self, candidate: dict[str, Any]) -> dict[str, Any]:
        """Persist a new candidate and return the stored record with generated fields."""
        return self._db.insert(TABLE, candidate)

    def get_by_id(self, candidate_id: int) -> dict[str, Any] | None:
        """Fetch a single candidate by primary key."""
        return self._db.get(TABLE, candidate_id)

    def list_all(self) -> list[dict[str, Any]]:
        """Return every candidate record."""
        return self._db.list_all(TABLE)

    def update(self, candidate_id: int, candidate: dict[str, Any]) -> dict[str, Any] | None:
        """Full replacement update. Returns ``None`` if the candidate does not exist."""
        return self._db.update(TABLE, candidate_id, candidate)

    def partial_update(self, candidate_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Merge *updates* into an existing candidate. Returns ``None`` if not found."""
        return self._db.partial_update(TABLE, candidate_id, updates)

    def delete(self, candidate_id: int) -> bool:
        """Remove a candidate. Returns ``True`` if a record was actually deleted."""
        return self._db.delete(TABLE, candidate_id)
