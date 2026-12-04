"""Identity business logic backed exclusively by TinyDB."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from passlib.hash import bcrypt
from tinydb import Query

from src.auth.models import Profile, ProfileUpdate, User, UserCreate, UserUpdate
from src.common.database import db

# Prevent duplicate registrations within this single-process identity authority.
_identity_lock = threading.RLock()


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def find_user_by_email(email: str) -> dict[str, Any] | None:
    query = Query()
    with _identity_lock:
        return db._db.table("users").get(query.email == normalize_email(email))


def get_user(user_id: str) -> dict[str, Any] | None:
    query = Query()
    with _identity_lock:
        return db._db.table("users").get(query.id == user_id)


def list_users() -> list[dict[str, Any]]:
    with _identity_lock:
        return list(db._db.table("users").all())


def get_profile(user_id: str) -> dict[str, Any] | None:
    query = Query()
    with _identity_lock:
        return db._db.table("profiles").get(query.user_id == user_id)


def create_user(data: UserCreate) -> dict[str, Any]:
    email = normalize_email(str(data.email))
    with _identity_lock:
        if find_user_by_email(email):
            raise HTTPException(
                status_code=409, detail="Email is already registered")
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            email=email,
            hashed_password=bcrypt.hash(data.password),
            # Registration never grants privileges from caller input.
            role="user",
        ).model_dump(mode="json")
        profile = Profile(
            id=str(uuid.uuid4()), user_id=user_id, name=data.name,
            phone=data.phone, address=data.address,
        ).model_dump()
        # Both writes are within the same process lock; roll back on failure.
        users_table, profiles_table = db._db.table(
            "users"), db._db.table("profiles")
        users_table.insert(user)
        try:
            profiles_table.insert(profile)
        except Exception:
            users_table.remove(Query().id == user_id)
            raise
        return user


def update_user(user_id: str, data: UserUpdate) -> dict[str, Any]:
    with _identity_lock:
        user = get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        updates = data.model_dump(exclude_unset=True, exclude_none=True)
        if "email" in updates:
            updates["email"] = normalize_email(str(updates["email"]))
            duplicate = find_user_by_email(updates["email"])
            if duplicate and duplicate["id"] != user_id:
                raise HTTPException(
                    status_code=409, detail="Email is already registered")
        if "password" in updates:
            updates["hashed_password"] = bcrypt.hash(updates.pop("password"))
        db._db.table("users").update(updates, Query().id == user_id)
        return get_user(user_id) or user


def delete_user(user_id: str) -> None:
    with _identity_lock:
        if not get_user(user_id):
            raise HTTPException(status_code=404, detail="User not found")
        db._db.table("profiles").remove(Query().user_id == user_id)
        db._db.table("users").remove(Query().id == user_id)


def update_profile(user_id: str, data: ProfileUpdate) -> dict[str, Any]:
    with _identity_lock:
        profile = get_profile(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")
        updates = data.model_dump(exclude_unset=True, exclude_none=True)
        db._db.table("profiles").update(updates, Query().user_id == user_id)
        return get_profile(user_id) or profile


def bootstrap_admin(email: str, password: str) -> None:
    """Create an initial administrator once; never overwrite or promote accounts."""
    if not email or not password:
        if email or password:
            raise ValueError(
                "BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD must be set together")
        return
    if not 8 <= len(password) <= 128:
        raise ValueError(
            "BOOTSTRAP_ADMIN_PASSWORD must be between 8 and 128 characters")
    normalized_email = normalize_email(email)
    with _identity_lock:
        if find_user_by_email(normalized_email):
            return
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            email=normalized_email,
            hashed_password=bcrypt.hash(password),
            role="admin",
        ).model_dump(mode="json")
        profile = Profile(id=str(uuid.uuid4()), user_id=user_id).model_dump()
        db._db.table("users").insert(user)
        db._db.table("profiles").insert(profile)
