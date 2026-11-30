"""Users and authentication API router — HTTP layer."""

from fastapi import APIRouter, Depends

from src.common.auth import get_current_user
from src.users.schemas import (
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
)
from src.users.service import UsersService

router = APIRouter(tags=["auth"])
admin_router = APIRouter(prefix="/users", tags=["users"])


def _get_service() -> UsersService:
    """Dependency provider."""
    return UsersService()


# ── Authentication ──────────────────────────────────────────


@router.post("/auth/register", response_model=TokenResponse, status_code=201)
def register(
    body: UserCreate,
    service: UsersService = Depends(_get_service),
):
    """Register a new user and return a JWT token."""
    return service.register(
        email=body.email,
        password=body.password,
        display_name=body.display_name,
        role=body.role,
    )


@router.post("/auth/login", response_model=TokenResponse)
def login(
    body: UserLogin,
    service: UsersService = Depends(_get_service),
):
    """Authenticate with email and password, receive a JWT token."""
    return service.login(email=body.email, password=body.password)


@router.get("/auth/me", response_model=UserResponse)
def get_me(
    current_user: dict = Depends(get_current_user),
    service: UsersService = Depends(_get_service),
):
    """Return the currently authenticated user's profile."""
    return service.get_user(current_user["id"])


# ── User management ─────────────────────────────────────────


@admin_router.get("", response_model=list[UserResponse])
def list_users(
    current_user: dict = Depends(get_current_user),
    service: UsersService = Depends(_get_service),
):
    """List all users (admin)."""
    return service.list_users()


@admin_router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    current_user: dict = Depends(get_current_user),
    service: UsersService = Depends(_get_service),
):
    """Get a specific user by ID."""
    return service.get_user(user_id)


@admin_router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: int,
    current_user: dict = Depends(get_current_user),
    service: UsersService = Depends(_get_service),
):
    """Delete a user (admin)."""
    service.delete_user(user_id)
