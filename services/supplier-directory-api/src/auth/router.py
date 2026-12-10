"""Authentication, user-management, and self-service profile routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import ValidationError

from src.auth.models import (
    LoginRequest, ProfileResponse, ProfileUpdate, UserCreate, UserResponse, UserUpdate,
)
from src.auth.schemas_password_reset import (
    ChangePasswordRequest, ForgotPasswordRequest, PasswordResetResponse,
    ResetPasswordRequest,
)
from src.auth.security import (
    authenticate_password, create_access_token, get_current_user, require_admin,
)
from src.auth.service import (
    change_password, check_ip_rate_limit, check_password_reset_rate_limit,
    clean_expired_tokens, create_user, delete_user, find_user_by_email,
    get_profile, get_user, initiate_password_reset, list_users,
    record_audit_event, update_profile, update_user,
    verify_password_reset_token,
    _change_password_limits, _password_reset_ip_limits,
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


# ── Password Reset & Change ─────────────────────────────────


@auth_router.post(
    "/forgot-password",
    response_model=PasswordResetResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def forgot_password(
    data: ForgotPasswordRequest,
    request: Request,
) -> PasswordResetResponse:
    """Request a password reset email.

    Always returns 202 Accepted to prevent user enumeration.
    """
    client_ip = request.client.host if request.client else "unknown"
    if not check_password_reset_rate_limit(str(data.email)):
        raise HTTPException(status_code=429, detail="Too many requests. Please try again later.")
    initiate_password_reset(str(data.email), client_ip=client_ip)
    return PasswordResetResponse()


@auth_router.post("/reset-password")
def reset_password(
    data: ResetPasswordRequest,
    request: Request,
) -> dict[str, str]:
    """Reset a password using a token from the email link."""
    # Per-IP rate limit: 5 attempts per 15 minutes
    client_ip = request.client.host if request.client else "unknown"
    if not check_ip_rate_limit(client_ip, _password_reset_ip_limits, 15, 5):
        record_audit_event(
            event_type="password_reset_failed",
            ip_address=client_ip,
            success=False,
            detail="Rate-limited (per-IP)",
        )
        raise HTTPException(status_code=429, detail="Too many attempts. Please try again later.")

    user_id = verify_password_reset_token(data.token)
    if not user_id:
        record_audit_event(
            event_type="password_reset_failed",
            ip_address=client_ip,
            success=False,
            detail="Invalid or expired reset token",
        )
        raise HTTPException(
            status_code=422,
            detail="Invalid or expired reset token. Please request a new password reset link.",
        )
    user = get_user(user_id)
    update_user(user_id, UserUpdate(password=data.new_password))
    record_audit_event(
        event_type="password_reset_completed",
        user_id=user_id,
        email=user.get("email", "") if user else "",
        ip_address=client_ip,
        success=True,
        detail="Password reset completed successfully",
    )
    return {"message": "Password updated successfully."}


@auth_router.post("/change-password")
def change_password_endpoint(
    data: ChangePasswordRequest,
    request: Request,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, str]:
    """Change the authenticated user's password."""
    # Per-user rate limit: 3 changes per 5 minutes
    client_ip = request.client.host if request.client else "unknown"
    if not check_ip_rate_limit(
        current_user["id"], _change_password_limits, 5, 3
    ):
        record_audit_event(
            event_type="password_change_failed",
            user_id=current_user["id"],
            email=current_user.get("email", ""),
            ip_address=client_ip,
            success=False,
            detail="Rate-limited (per-user)",
        )
        raise HTTPException(status_code=429, detail="Too many attempts. Please try again later.")
    change_password(current_user["id"], data.current_password, data.new_password, client_ip=client_ip)
    return {"message": "Password changed successfully."}
