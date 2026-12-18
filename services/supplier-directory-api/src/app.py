"""
HealthCore — Supplier Directory API

A lightweight FastAPI service for managing HealthCore's clinical and
technology suppliers across the US and UK.

Usage:
    uvicorn src.app:app --reload --port 8002
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from contextlib import asynccontextmanager

from src.common.exceptions import AppError, NotFoundError, ValidationError
from src.common.settings import settings
from src.auth.router import auth_router, profiles_router, users_router
from src.auth.service import bootstrap_admin
from src.suppliers.router import router as suppliers_router
from src.auth.service import clean_expired_tokens
from src.inventory.router import router as inventory_router
from src.inventory.database import create_tables as create_inventory_tables


# ── Lifespan handler ────────────────────────────────────────


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Validate auth configuration and optionally create the first admin on startup."""
    if len(settings.jwt_secret_key) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must be configured with at least 32 characters")
    if not settings.password_reset_secret:
        print("⚠ PASSWORD_RESET_SECRET is not set — password reset flow will be disabled")
    bootstrap_admin(settings.bootstrap_admin_email,
                    settings.bootstrap_admin_password)
    clean_expired_tokens()
    if settings.database_url:
        try:
            create_inventory_tables()
            print("✓ Inventory tables created in Supabase PostgreSQL")
        except Exception as exc:
            print(f"⚠ Could not create inventory tables: {exc}")
    else:
        print("⚠ DATABASE_URL not set — inventory features will be unavailable")
    yield


# ── Application factory ─────────────────────────────────────

app = FastAPI(
    title=settings.api_title,
    description=settings.api_description,
    version=settings.api_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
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
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(profiles_router)
app.include_router(inventory_router)


# ── Health-check ────────────────────────────────────────────


@app.get("/", tags=["system"])
def root():
    """Serve the supplier directory UI at the service root."""
    dashboard = Path(__file__).parent / "suppliers" / "dashboard.html"
    return FileResponse(dashboard, media_type="text/html")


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
