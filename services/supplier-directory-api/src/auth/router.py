"""Authentication, user-management, and self-service profile routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import ValidationError

from src.auth.models import (
    LoginRequest, ProfileResponse, ProfileUpdate, UserCreate, UserResponse, UserUpdate,
)
from src.auth.security import (
    authenticate_password, create_access_token, get_current_user, require_admin,
)
from src.auth.service import (
    create_user, delete_user, find_user_by_email, get_profile, get_user,
    list_users, update_profile, update_user,
)
from src.common.settings import settings

users_router = APIRouter(prefix="/users", tags=["users"])
profiles_router = APIRouter(prefix="/profiles", tags=["profiles"])
auth_router = APIRouter(prefix="/auth", tags=["auth"])


@users_router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    data: UserCreate,
    x_registration_secret: str | None = Header(default=None),
) -> dict[str, Any]:
    """Register a USER and linked profile.

    Registration is disabled unless REGISTRATION_SECRET is configured.
    A matching invitation header is required before any account is created.
    """
    if not settings.registration_secret:
        raise HTTPException(
            status_code=503,
            detail="Registration is unavailable until an invitation secret is configured",
        )
    if x_registration_secret != settings.registration_secret:
        raise HTTPException(
            status_code=403, detail="Invalid registration secret")
    return create_user(data)


@users_router.get("", response_model=list[UserResponse])
def read_users(_admin: dict[str, Any] = Depends(require_admin)) -> list[dict[str, Any]]:
    return list_users()


@users_router.get("/{user_id}", response_model=UserResponse)
def read_user(
    user_id: str, current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    if current_user["id"] != user_id and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403, detail="Cannot access another user's account")
    user = get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@users_router.put("/{user_id}", response_model=UserResponse)
def edit_user(
    user_id: str,
    data: UserUpdate,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    if current_user["id"] != user_id and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403, detail="Cannot update another user's account")
    return update_user(user_id, data)


@users_router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_user(
    user_id: str, current_user: dict[str, Any] = Depends(get_current_user),
) -> None:
    if current_user["id"] != user_id and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403, detail="Cannot delete another user's account")
    if current_user["id"] == user_id and current_user.get("role") == "admin":
        raise HTTPException(
            status_code=403, detail="Administrators cannot delete their own account")
    delete_user(user_id)


@profiles_router.get("/me", response_model=ProfileResponse)
def read_my_profile(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    profile = get_profile(current_user["id"])
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@profiles_router.put("/me", response_model=ProfileResponse)
def edit_my_profile(
    data: ProfileUpdate, current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    return update_profile(current_user["id"], data)


@auth_router.post(
    "/login",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {"schema": LoginRequest.model_json_schema()},
                "application/x-www-form-urlencoded": {
                    "schema": {
                        "type": "object",
                        "required": ["username", "password"],
                        "properties": {
                            "username": {"type": "string", "format": "email"},
                            "password": {"type": "string"},
                        },
                    }
                },
            },
        }
    },
)
async def login(request: Request) -> dict[str, str]:
    """Authenticate with JSON email/password or OAuth2-compatible form fields."""
    if "application/json" in request.headers.get("content-type", ""):
        try:
            credentials = LoginRequest.model_validate(await request.json())
        except (ValidationError, ValueError):
            raise HTTPException(
                status_code=422, detail="Invalid login request")
        email, password = str(credentials.email), credentials.password
    else:
        form_data = await request.form()
        email = str(form_data.get("email") or form_data.get("username") or "")
        password = str(form_data.get("password") or "")

    user = find_user_by_email(email)
    if not user or not user.get("is_active") or not authenticate_password(
        password, user.get("hashed_password", "")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"access_token": create_access_token(user["id"]), "token_type": "bearer"}


@auth_router.get("/me")
def read_me(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    profile = get_profile(current_user["id"])
    return {
        "id": current_user["id"],
        "email": current_user["email"],
        "role": current_user["role"],
        "profile": ({"name": profile["name"], "phone": profile["phone"], "address": profile["address"]}
                    if profile else None),
    }


@auth_router.get("/validate")
def validate_identity(
    current_user: dict[str, Any] = Depends(get_current_user),
    x_identity_service_token: str | None = Header(default=None),
) -> dict[str, str]:
    """Internal identity lookup for the Incident API service connection."""
    if not settings.identity_service_token or x_identity_service_token != settings.identity_service_token:
        raise HTTPException(
            status_code=403, detail="Service authentication failed")
    return {"id": current_user["id"], "email": current_user["email"], "role": current_user["role"]}
