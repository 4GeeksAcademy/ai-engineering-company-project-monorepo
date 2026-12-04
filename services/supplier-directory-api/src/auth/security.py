"""Password, JWT, and authorization helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.hash import bcrypt

from src.auth.service import get_user
from src.common.settings import settings

ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def create_access_token(user: dict[str, Any] | str) -> str:
    if len(settings.jwt_secret_key) < 32:
        raise HTTPException(status_code=503, detail="Token signing is not configured")
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode(
        {"sub": user["id"] if isinstance(user, dict) else user, "exp": expires},
        settings.jwt_secret_key,
        algorithm=ALGORITHM,
    )


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.verify(password, hashed_password)
    except (ValueError, TypeError):
        return False


authenticate_password = verify_password


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict[str, Any]:
    if len(settings.jwt_secret_key) < 32:
        raise HTTPException(status_code=503, detail="Token validation is not configured")
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not isinstance(user_id, str):
            raise JWTError("Missing subject")
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    user = get_user(user_id)
    if not user or not user.get("is_active", True):
        raise HTTPException(status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    return user


def require_admin(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return user


def require_service_token(service_token: str | None) -> None:
    from secrets import compare_digest

    if not settings.identity_service_token:
        raise HTTPException(status_code=503, detail="Identity service authentication is not configured")
    if not service_token or not compare_digest(service_token, settings.identity_service_token):
        raise HTTPException(status_code=403, detail="Invalid service credentials")