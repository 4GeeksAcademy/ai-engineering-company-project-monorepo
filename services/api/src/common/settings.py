"""
Application settings loaded from environment variables / .env.

Attributes:
    app_name: Display name for the API.
    app_version: Version string (semver).
    cors_origins: List of allowed CORS origins (parsed from comma-separated env var).
    host: Host address to bind the server to.
    port: Port number to bind the server to.
    log_level: Logging verbosity.
"""

from __future__ import annotations
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "HealthCore Incident Analyzer"
    app_version: str = "1.0.0"
    cors_origins: List[str] = ["*"]
    host: str = "0.0.0.0"
    port: int = 8001
    log_level: str = "info"
    identity_api_url: str = "http://localhost:8002"
    identity_service_token: str = ""

    model_config = {"env_prefix": "HC_INCIDENT_", "env_file": ".env"}


settings = Settings()
