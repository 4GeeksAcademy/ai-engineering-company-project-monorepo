"""
HealthCore — Incident File Analysis API

A lightweight FastAPI service that accepts CSV uploads of patient incident
records, validates each row, computes summary statistics, and returns a JSON
analysis. Results can also be downloaded as a CSV file.

Usage:
    uvicorn src.app:app --reload --port 8001

Environment:
    Configuration via environment variables (prefix ``HC_INCIDENT_``) and/or
    a ``.env`` file. See ``src.common.settings`` for all available options.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.common.settings import settings
from src.incidents.router import router as incidents_router

logger = logging.getLogger(__name__)

# ── Application factory ─────────────────────────────────────

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API for uploading and analyzing HealthCare incident CSV files.",
)

# ── Middleware ───────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ─────────────────────────────────────────────────

app.include_router(incidents_router)


# ── Error handlers ──────────────────────────────────────────


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch unhandled exceptions and return a JSON error response."""
    logger.exception("Unhandled exception processing request: %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


# ── Root health-check ───────────────────────────────────────


@app.get("/", tags=["health"])
async def root() -> dict[str, str]:
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "running",
    }


# ── Entry-point (for debugging / direct execution) ──────────

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.app:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )
