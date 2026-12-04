"""Pydantic schemas for the positions domain."""

from typing import Optional

from pydantic import BaseModel, Field


class PositionCreate(BaseModel):
    """Payload for POST /positions."""

    title: str = Field(..., min_length=1, max_length=255,
                       description="Job title (unique)")
    department: str = Field(default="", max_length=255,
                            description="Department name")
    description: str = Field(default="", description="Position description")


class PositionUpdate(BaseModel):
    """Payload for PUT /positions/{id}."""

    title: str = Field(..., min_length=1, max_length=255)
    department: str = Field(default="", max_length=255)
    description: str = Field(default="")
    is_active: bool = Field(default=True)


class PositionPartialUpdate(BaseModel):
    """Payload for PATCH /positions/{id}."""

    title: Optional[str] = Field(None, min_length=1, max_length=255)
    department: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class PositionResponse(BaseModel):
    """Shape of a single position in API responses."""

    id: int
    title: str
    department: str
    description: str
    is_active: bool
    created_at: Optional[float] = None
    updated_at: Optional[float] = None

    class Config:
        from_attributes = True
