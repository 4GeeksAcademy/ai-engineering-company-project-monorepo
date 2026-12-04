"""Pydantic schemas for the users domain."""

from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Payload for POST /auth/register."""

    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    display_name: str = Field(..., min_length=1, max_length=255)
    role: str = Field(default="recruiter", max_length=50)


class UserLogin(BaseModel):
    """Payload for POST /auth/login."""

    email: EmailStr
    password: str = Field(..., min_length=1)


class UserResponse(BaseModel):
    """Shape of a user in API responses (no password)."""

    id: int
    email: str
    display_name: str
    role: str
    is_active: bool
    created_at: Optional[float] = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """Response returned on successful login/register."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
