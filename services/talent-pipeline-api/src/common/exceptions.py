"""
Domain-specific exceptions with clear, auditable messages.

HealthCore's no-silent-failures policy requires that every error
produces a visible, meaningful signal. These exceptions are caught
by the FastAPI exception handlers in ``app.py`` and translated into
consistent JSON error responses.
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


class StatusTransitionError(ValidationError):
    """Raised when an invalid candidate-status transition is attempted."""

    def __init__(
        self,
        current: str,
        attempted: str,
    ) -> None:
        super().__init__(
            message=(
                f"Cannot transition candidate status from '{current}' "
                f"to '{attempted}'. The allowed transitions from "
                f"'{current}' are limited per the recruitment workflow."
            ),
            field="status",
        )


class StageTransitionError(ValidationError):
    """Raised when an invalid candidate-stage transition is attempted."""

    def __init__(self, current: str, attempted: str) -> None:
        super().__init__(
            message=(
                f"Cannot transition candidate stage from '{current}' "
                f"to '{attempted}'. The allowed transitions from "
                f"'{current}' are limited per the recruitment workflow."
            ),
            field="stage",
        )
