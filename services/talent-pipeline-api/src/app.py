"""
HealthCore Digital — Talent Pipeline Tracker API

A Layered FastAPI backend with domain-based organisation (candidates, notes,
recruitment, users). Follows the architecture documented in
``services/architecture.md``.

Usage:
    uvicorn src.app:app --reload --port 8000

Environment:
    Configuration is read from environment variables (and ``.env`` if
    present) via ``src.common.settings``. See ``.env.example`` for all
    available variables.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.candidates.router import router as candidates_router
from src.common.exceptions import AppError, NotFoundError, ValidationError
from src.common.settings import settings
from src.notes.router import router as notes_router
from src.positions.router import router as positions_router
from src.users.router import admin_router as users_admin_router
from src.users.router import router as auth_router

# ── Application factory ─────────────────────────────────────

app = FastAPI(
    title=settings.api_title,
    description=settings.api_description,
    version=settings.api_version,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Domain routers ──────────────────────────────────────────

app.include_router(candidates_router)
app.include_router(notes_router)
app.include_router(positions_router)
app.include_router(auth_router)
app.include_router(users_admin_router)


# ── Health-check ────────────────────────────────────────────


@app.get("/", tags=["system"])
def root():
    """Welcome landing page for the Talent Pipeline API."""
    return {
        "service": "HealthCore — Talent Pipeline Tracker API",
        "version": settings.api_version,
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
        "health": "/health",
    }


@app.get("/health", tags=["system"])
def health_check():
    """Lightweight health-check endpoint for monitoring."""
    return {"status": "healthy", "service": "talent-pipeline-api"}


# ── Global exception handlers ───────────────────────────────
# HealthCore mandate: no silent failures. Every error produces a
# visible, structured JSON response.


@app.exception_handler(NotFoundError)
async def not_found_handler(_request: Request, exc: NotFoundError):
    return JSONResponse(
        status_code=404,
        content={
            "error": "not_found",
            "message": exc.message,
            "detail": exc.detail,
        },
    )


@app.exception_handler(ValidationError)
async def validation_error_handler(_request: Request, exc: ValidationError):
    """Validation errors produce a 422."""
    return JSONResponse(
        status_code=422,
        content={
            "error": exc.__class__.__name__,
            "message": exc.message,
            "detail": exc.detail,
        },
    )


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError):
    """Catch all other application-level errors with a consistent shape (400)."""
    return JSONResponse(
        status_code=400,
        content={
            "error": exc.__class__.__name__,
            "message": exc.message,
            "detail": exc.detail,
        },
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(_request: Request, exc: Exception):
    """Last-resort handler for unexpected errors — never silent."""
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "An unexpected error occurred. The team has been notified.",
        },
    )
