"""
Pydantic schemas for the candidates domain.

These define the public contract of the API: request bodies and response shapes.
Validation decorators (e.g., field constraints) live here; business-rule validation
belongs in the service layer.
"""

from typing import Optional

from pydantic import BaseModel, EmailStr, Field


# ── Request schemas ─────────────────────────────────────────

class CandidateCreate(BaseModel):
    """Payload for POST /candidates."""

    name: str = Field(..., min_length=1, max_length=255,
                      description="Full name of the candidate")
    email: EmailStr
    position_id: Optional[int] = Field(None,
                                       description="ID of the position applied for")
    phone: str = Field(default="", max_length=50,
                       description="Contact phone number")
    referral_source: str = Field(
        default="",
        max_length=255,
        description="How the candidate learned about the opening",
    )


class CandidateUpdate(BaseModel):
    """Payload for PUT /candidates/{id} (full replacement)."""

    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    position_id: Optional[int] = Field(None)
    phone: str = Field(default="", max_length=50)
    referral_source: str = Field(default="", max_length=255)
    status: str = Field(..., description="Machine-readable status value")
    stage: str = Field(..., description="Machine-readable stage value")


class CandidatePartialUpdate(BaseModel):
    """Payload for PATCH /candidates/{id} (partial update)."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    position_id: Optional[int] = None
    phone: Optional[str] = Field(None, max_length=50)
    referral_source: Optional[str] = Field(None, max_length=255)
    status: Optional[str] = None
    stage: Optional[str] = None


# ── Response schemas ────────────────────────────────────────

class CandidateResponse(BaseModel):
    """Shape of a single candidate in API responses."""

    id: int
    name: str
    email: str
    position_id: Optional[int] = None
    phone: str
    referral_source: str
    status: str
    stage: str
    created_at: Optional[float] = None

    class Config:
        from_attributes = True


class CandidateListResponse(BaseModel):
    """Wrapper for paginated/filtered candidate lists."""

    items: list[CandidateResponse]
    total: int
