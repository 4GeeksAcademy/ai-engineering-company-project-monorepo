"""
Centralised settings for the Talent Pipeline API.

Reads configuration from environment variables (and ``.env`` in the
service root via ``python-dotenv``) with sensible local-development
defaults.

HealthCore requirement: Environment-specific configuration prevents
drift between local, staging, and production deployments.

Usage:
    from src.common.settings import settings

    settings.environment       # "development", "staging", or "production"
    settings.cors_origins      # list of allowed origins
    settings.database_url      # connection string (empty = in-memory)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

# ── Load .env from the service root ─────────────────────────
# This must run before any code that reads environment variables.

try:
    from dotenv import load_dotenv

    _env_path = Path(__file__).resolve().parents[2] / ".env"
    if _env_path.exists():
        load_dotenv(_env_path, override=False)
except ImportError:
    pass  # python-dotnet is optional; env vars can be set manually


# ── Helpers ─────────────────────────────────────────────────

def _bool(value: str | None, default: bool = False) -> bool:
    """Parse a string into a boolean."""
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _list(value: str | None, default: list[str] | None = None) -> list[str]:
    """Parse a comma-separated string into a list."""
    if not value:
        return default or []
    return [item.strip() for item in value.split(",") if item.strip()]


# ── Settings ─────────────────────────────────────────────────


@dataclass
class Settings:
    """Application-wide configuration.

    Values are read from environment variables so the same codebase
    can run in local, staging, and production without modification.
    """

    # ── API metadata ────────────────────────────────────────

    api_title: str = field(
        default_factory=lambda: os.getenv(
            "API_TITLE", "HealthCore Talent Pipeline Tracker API"
        )
    )
    api_version: str = field(
        default_factory=lambda: os.getenv("API_VERSION", "0.1.0")
    )
    api_description: str = field(
        default_factory=lambda: os.getenv(
            "API_DESCRIPTION",
            (
                "Central backend for the HealthCore Talent Pipeline Tracker. "
                "Manages candidate records, interview notes, and recruitment "
                "workflows across 12 clinics in the US and UK."
            ),
        )
    )

    # ── Runtime environment ─────────────────────────────────

    environment: str = field(
        default_factory=lambda: os.getenv("ENVIRONMENT", "development")
    )

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def is_development(self) -> bool:
        return self.environment.lower() == "development"

    # ── Server ──────────────────────────────────────────────

    host: str = field(default_factory=lambda: os.getenv("HOST", "0.0.0.0"))
    port: int = field(
        default_factory=lambda: int(os.getenv("PORT", "8000"))
    )
    reload: bool = field(
        default_factory=lambda: _bool(os.getenv("RELOAD"), default=True)
    )

    # ── CORS ────────────────────────────────────────────────
    # In production, restrict to the actual frontend origin(s).

    cors_origins: list[str] = field(
        default_factory=lambda: _list(
            os.getenv("CORS_ORIGINS"),
            default=["*"],
        )
    )

    # ── Database ────────────────────────────────────────────
    # When empty, the in-memory store is used. Set to a PostgreSQL
    # connection string for production.

    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", "")
    )

    # ── Logging ─────────────────────────────────────────────

    log_level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "info").lower()
    )

    # ── Authentication ────────────────────────────────────────

    jwt_secret: str = field(
        default_factory=lambda: os.getenv(
            "JWT_SECRET", "dev-secret-change-in-production")
    )
    jwt_algorithm: str = field(
        default_factory=lambda: os.getenv("JWT_ALGORITHM", "HS256")
    )
    jwt_expiry_minutes: int = field(
        default_factory=lambda: int(os.getenv("JWT_EXPIRY_MINUTES", "480"))
    )


# ── Singleton ───────────────────────────────────────────────
# Import ``settings`` from anywhere in the application to get the
# same initialised instance.

settings = Settings()
