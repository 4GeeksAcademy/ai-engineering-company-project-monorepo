"""Email delivery backends for password reset and other notifications."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import ClassVar

logger = logging.getLogger(__name__)


class EmailBackend(ABC):
    """Abstract email delivery backend."""

    @abstractmethod
    def send_password_reset(self, to_email: str, reset_url: str) -> None:
        """Send a password reset email. Must not raise on failure — log instead."""


class ConsoleEmailBackend(EmailBackend):
    """Development backend that logs emails to the console."""

    def send_password_reset(self, to_email: str, reset_url: str) -> None:
        logger.info(
            "📧 PASSWORD RESET EMAIL\n"
            f"  To: {to_email}\n"
            f"  URL: {reset_url}\n"
            "  [Console backend — no email sent]"
        )


class ResendEmailBackend(EmailBackend):
    """Production backend using the Resend API."""

    def __init__(self, api_key: str, from_email: str, from_name: str = "") -> None:
        self.api_key = api_key
        self.from_email = from_email
        self.from_name = from_name

    def send_password_reset(self, to_email: str, reset_url: str) -> None:
        # resend is an optional dependency — only needed in production
        import resend  # type: ignore[import-untyped]

        resend.api_key = self.api_key
        try:
            resend.Emails.send(
                {
                    "from": f"{self.from_name} <{self.from_email}>"
                    if self.from_name
                    else self.from_email,
                    "to": [to_email],
                    "subject": "Reset your HealthCore password",
                    "html": (
                        f"<p>You requested a password reset.</p>"
                        f'<p><a href="{reset_url}">'
                        f"Click here to reset your password"
                        f"</a></p>"
                        f"<p>This link expires in 15 minutes. "
                        f"If you didn't request this, ignore this email.</p>"
                    ),
                }
            )
        except Exception:
            logger.exception(
                "Failed to send password reset email via Resend"
            )


def get_email_backend() -> EmailBackend:
    """Resolve the email backend based on current settings."""
    from src.common.settings import settings

    if settings.resend_api_key:
        return ResendEmailBackend(
            api_key=settings.resend_api_key,
            from_email=settings.email_from,
            from_name=settings.email_from_name,
        )
    return ConsoleEmailBackend()
