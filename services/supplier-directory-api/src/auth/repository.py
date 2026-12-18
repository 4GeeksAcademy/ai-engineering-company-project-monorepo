"""Identity persistence adapter for the target branch's in-memory database.

The legacy database owns an integer ``id`` field. Identity records therefore
store their UUID as ``identity_id`` and expose it as ``id`` at this boundary.
"""

from __future__ import annotations

from typing import Any

from src.common.database import db


class IdentityRepository:
    """Store identity records using the existing InMemoryDB CRUD interface."""

    @staticmethod
    def _expose_identity_id(record: dict[str, Any] | None) -> dict[str, Any] | None:
        if record is None:
            return None
        exposed = dict(record)
        exposed["id"] = exposed.pop("identity_id")
        return exposed

    @staticmethod
    def _store_identity_id(record: dict[str, Any]) -> dict[str, Any]:
        stored = dict(record)
        stored["identity_id"] = stored.pop("id")
        stored.pop("created_at", None)
        return stored

    @classmethod
    def _find(cls, table: str, field: str, value: str) -> dict[str, Any] | None:
        record = next((row for row in db.list_(table) if row.get(field) == value), None)
        exposed = cls._expose_identity_id(record)
        if exposed is not None and table == "users":
            exposed["created_at"] = record.get("created_at")
        return exposed

    @classmethod
    def find_user_by_email(cls, email: str) -> dict[str, Any] | None:
        return cls._find("users", "email", email)

    @classmethod
    def get_user(cls, user_id: str) -> dict[str, Any] | None:
        return cls._find("users", "identity_id", user_id)

    @classmethod
    def list_users(cls) -> list[dict[str, Any]]:
        return [
            {**cls._expose_identity_id(row), "created_at": row.get("created_at")}
            for row in db.list_("users")
        ]

    @classmethod
    def get_profile(cls, user_id: str) -> dict[str, Any] | None:
        return cls._find("profiles", "user_id", user_id)

    @classmethod
    def insert_user(cls, user: dict[str, Any]) -> dict[str, Any]:
        stored = cls._store_identity_id(user)
        created_at = user.get("created_at")
        stored["created_at"] = created_at
        record = cls._expose_identity_id(db.insert("users", stored))
        return record

    @classmethod
    def insert_profile(cls, profile: dict[str, Any]) -> dict[str, Any]:
        return cls._expose_identity_id(db.insert("profiles", cls._store_identity_id(profile)))

    @classmethod
    def _update(cls, table: str, identity_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        record = next((row for row in db.list_(table) if row.get("identity_id") == identity_id), None)
        if record is None:
            return None
        previous_created_at = record.get("created_at")
        stored_updates = dict(updates)
        stored_updates.pop("created_at", None)
        if "id" in stored_updates:
            stored_updates["identity_id"] = stored_updates.pop("id")
        updated = cls._expose_identity_id(db.update(table, record["id"], stored_updates))
        if updated is not None and table == "users":
            updated["created_at"] = previous_created_at
        return updated

    @classmethod
    def update_user(cls, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        return cls._update("users", user_id, updates)

    @classmethod
    def update_profile(cls, profile_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        return cls._update("profiles", profile_id, updates)

    @classmethod
    def _delete(cls, table: str, identity_id: str) -> bool:
        record = next((row for row in db.list_(table) if row.get("identity_id") == identity_id), None)
        return record is not None and db.delete(table, record["id"])

    @classmethod
    def delete_user(cls, user_id: str) -> bool:
        return cls._delete("users", user_id)

    @classmethod
    def delete_profile(cls, profile_id: str) -> bool:
        return cls._delete("profiles", profile_id)
