"""Positions repository — data-access layer."""

from typing import Any

from src.common.database import InMemoryDB, get_db, is_postgres_configured
from src.common.models import PositionModel

TABLE = "positions"


class PositionsRepository:
    """Repository for position records."""

    def __init__(self, db: InMemoryDB | None = None) -> None:
        self._db = db or get_db()

    def create(self, position: dict[str, Any]) -> dict[str, Any]:
        return self._db.insert(TABLE, position)

    def get_by_id(self, position_id: int) -> dict[str, Any] | None:
        return self._db.get(TABLE, position_id)

    def get_by_title(self, title: str) -> dict[str, Any] | None:
        for p in self._db.list_all(TABLE):
            if p.get("title", "").lower() == title.lower():
                return p
        return None

    def list_all(self) -> list[dict[str, Any]]:
        return self._db.list_all(TABLE)

    def update(self, position_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        return self._db.update(TABLE, position_id, data)

    def partial_update(self, position_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        return self._db.partial_update(TABLE, position_id, updates)

    def delete(self, position_id: int) -> bool:
        return self._db.delete(TABLE, position_id)
