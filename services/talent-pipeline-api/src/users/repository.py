"""Users repository — data-access layer."""

from typing import Any

from sqlalchemy import select

from src.common.database import InMemoryDB, get_db, is_postgres_configured
from src.common.models import UserModel

TABLE = "users"


class UsersRepository:
    """Repository for user records."""

    def __init__(self, db: InMemoryDB | None = None) -> None:
        self._db = db or get_db()
        self._pg = is_postgres_configured()

    def create(self, user: dict[str, Any]) -> dict[str, Any]:
        return self._db.insert(TABLE, user)

    def get_by_id(self, user_id: int) -> dict[str, Any] | None:
        return self._db.get(TABLE, user_id)

    def get_by_email(self, email: str) -> dict[str, Any] | None:
        for user in self._db.list_all(TABLE):
            if user.get("email", "").lower() == email.lower():
                return user
        return None

    def list_all(self) -> list[dict[str, Any]]:
        return self._db.list_all(TABLE)

    def update(self, user_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        return self._db.update(TABLE, user_id, data)

    def delete(self, user_id: int) -> bool:
        return self._db.delete(TABLE, user_id)
