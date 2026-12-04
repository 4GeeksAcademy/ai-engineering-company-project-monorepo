"""
Centralised settings for the Supplier Directory API.

Reads configuration from environment variables (and ``.env`` in the
service root via ``python-dotenv``) with sensible local-development
defaults.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

# ── Load .env from the service root ─────────────────────────

try:
    from dotenv import load_dotenv

    _env_path = Path(__file__).resolve().parents[2] / ".env"
    if _env_path.exists():
        load_dotenv(_env_path, override=False)
except ImportError:
    pass


# ── Helpers ─────────────────────────────────────────────────


def _list(value: str | None, default: list[str] | None = None) -> list[str]:
    """Parse a comma-separated string into a list."""
    if not value:
        return default or []
    return [item.strip() for item in value.split(",") if item.strip()]


# ── Settings ─────────────────────────────────────────────────


@dataclass
class Settings:
    """Application-wide configuration."""

    # ── API metadata ────────────────────────────────────────

    api_title: str = field(
        default_factory=lambda: os.getenv(
            "API_TITLE", "HealthCore — Supplier Directory API"
        )
    )
    api_version: str = field(
        default_factory=lambda: os.getenv("API_VERSION", "1.0.0")
    )
    api_description: str = field(
        default_factory=lambda: os.getenv(
            "API_DESCRIPTION",
            (
                "Centralised registry of HealthCore's clinical and technology "
                "suppliers across the US and UK. Supports compliance-agreement "
                "tracking (BAA/DPA), rate management, and supplier lifecycle."
            ),
        )
    )

    # ── Runtime environment ─────────────────────────────────

    environment: str = field(
        default_factory=lambda: os.getenv("ENVIRONMENT", "development")
    )
    debug: bool = field(
        default_factory=lambda: os.getenv("DEBUG", "true").strip().lower()
        in ("1", "true", "yes", "on")
    )
    log_level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "info")
    )

    # ── CORS ────────────────────────────────────────────────

    cors_origins: List[str] = field(
        default_factory=lambda: _list(os.getenv("CORS_ORIGINS"), ["*"])
    )

    # ── Server ──────────────────────────────────────────────

    host: str = field(default_factory=lambda: os.getenv("HOST", "0.0.0.0"))
    port: int = field(
        default_factory=lambda: int(os.getenv("PORT", "8002"))
    )

    # ── Seed data ───────────────────────────────────────────

    seed_on_startup: bool = field(
        default_factory=lambda: os.getenv(
            "SEED_ON_STARTUP", "true").strip().lower()
        in ("1", "true", "yes", "on")
    )

    # ── Authentication (secrets must be provided by deployment environment) ──
    jwt_secret_key: str = field(
        default_factory=lambda: os.getenv("JWT_SECRET_KEY", ""))
    access_token_expire_minutes: int = field(
        default_factory=lambda: int(
            os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    )
    registration_secret: str = field(
        default_factory=lambda: os.getenv("REGISTRATION_SECRET", ""))
    identity_service_token: str = field(
        default_factory=lambda: os.getenv("IDENTITY_SERVICE_TOKEN", ""))
    bootstrap_admin_email: str = field(
        default_factory=lambda: os.getenv("BOOTSTRAP_ADMIN_EMAIL", ""))
    bootstrap_admin_password: str = field(
        default_factory=lambda: os.getenv("BOOTSTRAP_ADMIN_PASSWORD", ""))


settings = Settings()
