"""
HealthCore — Supplier Directory API

A lightweight FastAPI service for managing HealthCore's clinical and
technology suppliers across the US and UK.

Usage:
    uvicorn src.app:app --reload --port 8002
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.common.exceptions import AppError, NotFoundError, ValidationError
from src.common.settings import settings
from src.suppliers.router import router as suppliers_router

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

app.include_router(suppliers_router)


# ── Health-check ────────────────────────────────────────────


@app.get("/", tags=["system"])
def root():
    """Welcome landing page for the Supplier Directory API."""
    return {
        "service": "HealthCore — Supplier Directory API",
        "version": settings.api_version,
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
        "health": "/health",
    }


@app.get("/health", tags=["system"])
def health_check():
    """Lightweight health-check endpoint for monitoring."""
    return {"status": "healthy", "service": "supplier-directory-api"}


# ── Global exception handlers ───────────────────────────────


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
    return JSONResponse(
        status_code=422,
        content={
            "error": "validation_error",
            "message": exc.message,
            "detail": exc.detail,
        },
    )


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError):
    return JSONResponse(
        status_code=400,
        content={
            "error": "application_error",
            "message": exc.message,
            "detail": exc.detail,
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Catch-all for unhandled exceptions — no silent failures."""
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "message": "An unexpected error occurred.",
        },
    )