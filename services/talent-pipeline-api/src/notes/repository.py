"""
Notes repository — data-access layer.

Notes are stored as records with a ``candidate_id`` foreign key
so they can be retrieved per-candidate without loading every note
in the system.
"""

from typing import Any

from src.common.database import InMemoryDB, get_db

TABLE = "notes"


class NotesRepository:
    """Repository for candidate notes."""

    def __init__(self, db: InMemoryDB | None = None) -> None:
        self._db = db or get_db()

    def create(self, note: dict[str, Any]) -> dict[str, Any]:
        """Persist a new note and return the stored record."""
        return self._db.insert(TABLE, note)

    def get_by_id(self, note_id: int) -> dict[str, Any] | None:
        """Fetch a single note by primary key."""
        return self._db.get(TABLE, note_id)

    def list_by_candidate(self, candidate_id: int) -> list[dict[str, Any]]:
        """Return all notes belonging to a specific candidate."""
        all_notes = self._db.list_all(TABLE)
        return [n for n in all_notes if n.get("candidate_id") == candidate_id]

    def delete(self, note_id: int) -> bool:
        """Remove a note. Returns ``True`` if a record was removed."""
        return self._db.delete(TABLE, note_id)

    def delete_by_candidate(self, candidate_id: int) -> int:
        """
        Remove all notes for a candidate (used when deleting a candidate).
        Returns the number of deleted notes.
        """
        notes = self.list_by_candidate(candidate_id)
        for n in notes:
            self._db.delete(TABLE, n["id"])
        return len(notes)
