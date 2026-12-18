"""
Domain-specific exceptions with clear, auditable messages.

HealthCore's no-silent-failures policy requires that every error
produces a visible, meaningful signal.
"""

from typing import Any


class AppError(Exception):
    """Base class for all application-level errors."""

    def __init__(self, message: str, detail: dict[str, Any] | None = None) -> None:
        self.message = message
        self.detail = detail or {}
        super().__init__(self.message)


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str, resource_id: int | str) -> None:
        super().__init__(
            message=f"{resource} with id '{resource_id}' not found.",
            detail={"resource": resource, "resource_id": resource_id},
        )


class ValidationError(AppError):
    """Raised when a business-rule validation fails."""

    def __init__(self, message: str, field: str | None = None) -> None:
        detail = {"field": field} if field else {}
        super().__init__(message=message, detail=detail)