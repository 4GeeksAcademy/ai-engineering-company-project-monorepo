"""
Pydantic schemas for the notes domain.
"""

from typing import Optional

from pydantic import BaseModel, Field


# ── Request schemas ─────────────────────────────────────────


class NoteCreate(BaseModel):
    """Payload for POST /candidates/{id}/notes."""

    content: str = Field(..., min_length=1, description="The note text")
    author: str = Field(default="", max_length=255,
                        description="Who wrote the note")


# ── Response schemas ────────────────────────────────────────


class NoteResponse(BaseModel):
    """Shape of a single note in API responses."""

    id: int
    candidate_id: int
    content: str
    author: str
    created_at: Optional[float] = None
