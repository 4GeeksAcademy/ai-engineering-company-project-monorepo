"""Identity business logic backed by the target branch InMemoryDB."""

from __future__ import annotations

import threading
import uuid
from typing import Any
from datetime import datetime, timezone

from fastapi import HTTPException
from passlib.hash import bcrypt

from src.auth.models import ProfileUpdate, UserCreate, UserUpdate
from src.auth.repository import IdentityRepository as repository

_lock = threading.RLock()


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def find_user_by_email(email: str) -> dict[str, Any] | None:
    return repository.find_user_by_email(normalize_email(email))


def get_user(user_id: str) -> dict[str, Any] | None:
    return repository.get_user(user_id)


def list_users() -> list[dict[str, Any]]:
    return repository.list_users()


def get_profile(user_id: str) -> dict[str, Any] | None:
    return repository.get_profile(user_id)


def create_user(data: UserCreate, *, role: str = "user") -> dict[str, Any]:
    email = normalize_email(str(data.email))
    with _lock:
        if find_user_by_email(email):
            raise HTTPException(status_code=409, detail="Email is already registered")
        user_id = str(uuid.uuid4())
        user = {
            "id": user_id,
            "email": email,
            "hashed_password": bcrypt.hash(data.password),
            "is_active": True,
            "role": role,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        profile = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "name": data.name,
            "phone": data.phone or "",
            "address": data.address or "",
        }
        saved_user = repository.insert_user(user)
        try:
            repository.insert_profile(profile)
        except Exception:
            repository.delete_user(user_id)
            raise
        return saved_user


def update_user(user_id: str, data: UserUpdate) -> dict[str, Any]:
    with _lock:
        user = get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        updates = data.model_dump(exclude_unset=True, exclude_none=True)
        if "email" in updates:
            updates["email"] = normalize_email(str(updates["email"]))
            duplicate = find_user_by_email(updates["email"])
            if duplicate and duplicate["id"] != user_id:
                raise HTTPException(status_code=409, detail="Email is already registered")
        if "password" in updates:
            updates["hashed_password"] = bcrypt.hash(updates.pop("password"))
        return repository.update_user(user_id, updates) or user


def delete_user(user_id: str) -> None:
    with _lock:
        if not get_user(user_id):
            raise HTTPException(status_code=404, detail="User not found")
        repository.delete_profile(user_id)
        repository.delete_user(user_id)


def update_profile(user_id: str, data: ProfileUpdate) -> dict[str, Any]:
    with _lock:
        profile = get_profile(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")
        updates = data.model_dump(exclude_unset=True, exclude_none=True)
        return repository.update_profile(profile["id"], updates) or profile


def bootstrap_admin(email: str, password: str) -> None:
    """Create a first administrator only when both bootstrap values are set."""
    if not email or not password:
        if email or password:
            raise ValueError("BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD must be set together")
        return
    if not 8 <= len(password) <= 128:
        raise ValueError("BOOTSTRAP_ADMIN_PASSWORD must be between 8 and 128 characters")
    with _lock:
        if find_user_by_email(email):
            return
        create_user(UserCreate(email=email, password=password), role="admin")
