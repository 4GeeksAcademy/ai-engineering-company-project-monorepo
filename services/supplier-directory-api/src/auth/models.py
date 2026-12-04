"""Request and response models for identity management."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field

from datetime import datetime, timezone


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=120)
    phone: str | None = None
    address: str | None = None
    role: str | None = None  # Deliberately ignored during public registration.


class User(BaseModel):
    id: str
    email: EmailStr
    hashed_password: str
    is_active: bool = True
    role: str = "user"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Profile(BaseModel):
    id: str
    user_id: str
    name: str = ""
    phone: str = ""
    address: str = ""


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    is_active: bool = True
    role: str
    created_at: datetime | None = None


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    phone: str | None = None
    address: str | None = None


class ProfileResponse(BaseModel):
    id: str
    user_id: str
    name: str = ""
    phone: str | None = None
    address: str | None = None