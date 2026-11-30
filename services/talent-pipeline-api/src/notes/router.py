"""
Notes API router — HTTP layer.

Notes are a sub-resource of candidates:
  GET    /candidates/{id}/notes   → list notes
  POST   /candidates/{id}/notes   → add note
  DELETE /notes/{noteId}          → remove note
"""

from fastapi import APIRouter, Depends

from src.notes.schemas import NoteCreate, NoteResponse
from src.notes.service import NotesService

router = APIRouter(tags=["notes"])


def _get_service() -> NotesService:
    """Dependency provider."""
    return NotesService()


# ── List notes for a candidate ──────────────────────────────


@router.get("/candidates/{candidate_id}/notes", response_model=list[NoteResponse])
def list_notes(
    candidate_id: int,
    service: NotesService = Depends(_get_service),
):
    """Retrieve all notes attached to a specific candidate."""
    notes = service.get_notes_for_candidate(candidate_id)
    return [NoteResponse(**n) for n in notes]


# ── Add a note ──────────────────────────────────────────────


@router.post("/candidates/{candidate_id}/notes", response_model=NoteResponse, status_code=201)
def add_note(
    candidate_id: int,
    body: NoteCreate,
    service: NotesService = Depends(_get_service),
):
    """Add a new note to a candidate's profile."""
    note = service.add_note(
        candidate_id, content=body.content, author=body.author)
    return NoteResponse(**note)


# ── Delete a note ───────────────────────────────────────────


@router.delete("/notes/{note_id}", status_code=204)
def delete_note(
    note_id: int,
    service: NotesService = Depends(_get_service),
):
    """Remove a note."""
    service.delete_note(note_id)
