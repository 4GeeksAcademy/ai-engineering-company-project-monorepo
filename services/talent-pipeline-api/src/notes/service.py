"""
Notes service — business-logic layer.

Manages the lifecycle of candidate interview notes, call summaries,
and recruiter comments.

HealthCore requirement: Notes must be visible only within a candidate's
detail view, never in list views. Access control (future) will be added here.
"""

from typing import Any

from src.common.exceptions import NotFoundError
from src.notes.repository import NotesRepository


class NotesService:
    """Business-logic service for candidate notes."""

    def __init__(self, repository: NotesRepository | None = None) -> None:
        self._repo = repository or NotesRepository()

    def get_notes_for_candidate(self, candidate_id: int) -> list[dict[str, Any]]:
        """Return all notes attached to a candidate, newest first."""
        notes = self._repo.list_by_candidate(candidate_id)
        notes.sort(key=lambda n: n.get("created_at", 0), reverse=True)
        return notes

    def add_note(self, candidate_id: int, content: str, author: str = "") -> dict[str, Any]:
        """Add a note to a candidate's profile."""
        record = {
            "candidate_id": candidate_id,
            "content": content,
            "author": author,
        }
        return self._repo.create(record)

    def delete_note(self, note_id: int) -> None:
        """Delete a note. Raises ``NotFoundError`` if missing."""
        if not self._repo.delete(note_id):
            raise NotFoundError("Note", note_id)
