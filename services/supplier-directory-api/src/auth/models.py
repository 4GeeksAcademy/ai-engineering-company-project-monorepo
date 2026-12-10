"""TinyDB identity records and safe API schemas."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Role = Literal["admin", "manager", "user"]


class User(BaseModel):
    id: str
    email: EmailStr
    hashed_password: str
    is_active: bool = True
    role: Role = "user"
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc))


class Profile(BaseModel):
    id: str
    user_id: str
    name: str = ""
    phone: str = ""
    address: str = ""


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Role = "user"
    name: str = ""
    phone: str = ""
    address: str = ""


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ProfileUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    address: str | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    is_active: bool
    role: Role
    created_at: datetime


class ProfileResponse(BaseModel):
    id: str
    user_id: str
    name: str
    phone: str
    address: str


# ── Audit Log ───────────────────────────────────────────────

AuditEventType = Literal[
    "password_reset_requested",
    "password_reset_completed",
    "password_reset_failed",
    "password_changed",
    "password_change_failed",
]


class AuditLogEntry(BaseModel):
    """A single auditable security event recorded in the database."""

    id: str
    event_type: AuditEventType
    email: str = ""
    user_id: str = ""
    ip_address: str = ""
    success: bool = True
    detail: str = ""
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc))
