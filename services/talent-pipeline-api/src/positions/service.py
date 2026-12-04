"""Positions service — business-logic layer.

Manages job positions that candidates apply for.
A position is a managed entity (title, department) so the HR team
can standardise job listings instead of typing free-text position names.
"""

from typing import Any

from fastapi import HTTPException, status

from src.common.exceptions import NotFoundError
from src.positions.repository import PositionsRepository


class PositionsService:
    """Business-logic service for position operations."""

    def __init__(self, repository: PositionsRepository | None = None) -> None:
        self._repo = repository or PositionsRepository()

    def create_position(self, title: str, department: str = "", description: str = "") -> dict[str, Any]:
        """Create a new position. Raises 409 if the title already exists."""
        existing = self._repo.get_by_title(title)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Position '{title}' already exists",
            )
        record = {
            "title": title,
            "department": department,
            "description": description,
            "is_active": True,
        }
        return self._repo.create(record)

    def get_position(self, position_id: int) -> dict[str, Any]:
        """Return a position or raise ``NotFoundError``."""
        position = self._repo.get_by_id(position_id)
        if position is None:
            raise NotFoundError("Position", position_id)
        return position

    def list_positions(self, active_only: bool = False) -> list[dict[str, Any]]:
        """Return positions, optionally filtered to active ones."""
        positions = self._repo.list_all()
        if active_only:
            positions = [p for p in positions if p.get("is_active", True)]
        positions.sort(key=lambda p: p.get("title", "").lower())
        return positions

    def update_position(self, position_id: int, data: dict[str, Any]) -> dict[str, Any]:
        """Full replacement update."""
        existing = self.get_position(position_id)

        # Check title uniqueness if it's being changed
        new_title = data.get("title", existing["title"])
        if new_title.lower() != existing["title"].lower():
            dup = self._repo.get_by_title(new_title)
            if dup and dup["id"] != position_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Position '{new_title}' already exists",
                )

        result = self._repo.update(position_id, data)
        if result is None:
            raise NotFoundError("Position", position_id)
        return result

    def patch_position(self, position_id: int, updates: dict[str, Any]) -> dict[str, Any]:
        """Partial update."""
        existing = self.get_position(position_id)

        # Check title uniqueness
        if "title" in updates:
            new_title = updates["title"]
            if new_title.lower() != existing["title"].lower():
                dup = self._repo.get_by_title(new_title)
                if dup and dup["id"] != position_id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Position '{new_title}' already exists",
                    )

        result = self._repo.partial_update(position_id, updates)
        if result is None:
            raise NotFoundError("Position", position_id)
        return result

    def delete_position(self, position_id: int) -> None:
        """Delete a position."""
        if not self._repo.delete(position_id):
            raise NotFoundError("Position", position_id)
