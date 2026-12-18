"""Password reset token model — SHA-256 hashed, single-use, time-expiring."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field


class PasswordResetToken(BaseModel):
    """A single-use, time-expiring password reset token stored as a hash."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    token_hash: str  # SHA-256 hex digest of the raw token
    expires_at: datetime
    used_at: datetime | None = None
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @property
    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) > self.expires_at

    @property
    def is_used(self) -> bool:
        return self.used_at is not None

    @property
    def is_valid(self) -> bool:
        return not self.is_expired and not self.is_used
