"""
Tests for the positions domain — CRUD and business rules.
"""

import pytest
from fastapi import HTTPException

from src.positions.service import PositionsService
from src.positions.repository import PositionsRepository
from src.common.exceptions import NotFoundError
from tests.conftest import make_position, db  # noqa: F401


@pytest.fixture
def service(db) -> PositionsService:  # noqa: F811
    return PositionsService(repository=PositionsRepository(db=db))


class TestCreatePosition:
    """POST /positions"""

    def test_create_position(self, service: PositionsService) -> None:
        pos = service.create_position(
            title="Nurse Practitioner",
            department="Clinical",
            description="Primary care provider",
        )
        assert pos["title"] == "Nurse Practitioner"
        assert pos["department"] == "Clinical"
        assert pos["description"] == "Primary care provider"
        assert pos["is_active"] is True
        assert "id" in pos
        assert "created_at" in pos

    def test_create_duplicate_title(self, service: PositionsService) -> None:
        service.create_position(title="Unique Title")
        with pytest.raises(HTTPException) as exc:
            service.create_position(title="Unique Title")
        assert exc.value.status_code == 409

    def test_create_duplicate_case_insensitive(self, service: PositionsService) -> None:
        service.create_position(title="Engineer")
        with pytest.raises(HTTPException) as exc:
            service.create_position(title="engineer")
        assert exc.value.status_code == 409

    def test_create_defaults(self, service: PositionsService) -> None:
        pos = service.create_position(title="Default Test")
        assert pos["department"] == ""
        assert pos["description"] == ""
        assert pos["is_active"] is True


class TestGetPosition:
    """GET /positions/{id}"""

    def test_get_existing(self, service: PositionsService, db) -> None:  # noqa: F811
        created = make_position(db, title="Get Test")
        pos = service.get_position(created["id"])
        assert pos["title"] == "Get Test"

    def test_get_nonexistent(self, service: PositionsService) -> None:
        with pytest.raises(NotFoundError):
            service.get_position(9999)


class TestListPositions:
    """GET /positions"""

    def test_list_all(self, service: PositionsService, db) -> None:  # noqa: F811
        make_position(db, title="B Position")
        make_position(db, title="A Position")
        positions = service.list_positions()
        assert len(positions) == 2
        # Should be sorted alphabetically by title
        assert positions[0]["title"] == "A Position"
        assert positions[1]["title"] == "B Position"

    def test_list_active_only(self, service: PositionsService, db) -> None:  # noqa: F811
        make_position(db, title="Active One", is_active=True)
        make_position(db, title="Inactive One", is_active=False)
        make_position(db, title="Active Two", is_active=True)
        active = service.list_positions(active_only=True)
        assert len(active) == 2
        assert all(p["is_active"] for p in active)

    def test_list_empty(self, service: PositionsService) -> None:
        assert service.list_positions() == []


class TestUpdatePosition:
    """PUT /positions/{id}"""

    def test_update_full(self, service: PositionsService, db) -> None:  # noqa: F811
        created = make_position(db, title="Old Title")
        updated = service.update_position(created["id"], {
            "title": "New Title",
            "department": "New Dept",
            "description": "New desc",
            "is_active": False,
        })
        assert updated["title"] == "New Title"
        assert updated["department"] == "New Dept"
        assert updated["is_active"] is False

    def test_update_duplicate_title(self, service: PositionsService, db) -> None:  # noqa: F811
        make_position(db, title="First Title")
        second = make_position(db, title="Second Title")
        with pytest.raises(HTTPException) as exc:
            service.update_position(second["id"], {
                                    "title": "First Title", "department": "", "description": "", "is_active": True})
        assert exc.value.status_code == 409

    def test_update_same_title_allowed(self, service: PositionsService, db) -> None:  # noqa: F811
        created = make_position(db, title="Same Title")
        # Updating with the same title should be allowed
        updated = service.update_position(created["id"], {
                                          "title": "Same Title", "department": "New", "description": "", "is_active": True})
        assert updated["title"] == "Same Title"

    def test_update_nonexistent(self, service: PositionsService) -> None:
        with pytest.raises(NotFoundError):
            service.update_position(
                9999, {"title": "X", "department": "", "description": "", "is_active": True})


class TestPatchPosition:
    """PATCH /positions/{id}"""

    def test_patch_title(self, service: PositionsService, db) -> None:  # noqa: F811
        created = make_position(db, title="Original")
        patched = service.patch_position(created["id"], {"title": "Patched"})
        assert patched["title"] == "Patched"
        assert patched["department"] == "Engineering"  # unchanged

    def test_patch_duplicate_title(self, service: PositionsService, db) -> None:  # noqa: F811
        make_position(db, title="Exists")
        created = make_position(db, title="Other")
        with pytest.raises(HTTPException) as exc:
            service.patch_position(created["id"], {"title": "Exists"})
        assert exc.value.status_code == 409

    def test_patch_active(self, service: PositionsService, db) -> None:  # noqa: F811
        created = make_position(db, title="Toggle")
        patched = service.patch_position(created["id"], {"is_active": False})
        assert patched["is_active"] is False

    def test_patch_partial_updates_only(self, service: PositionsService, db) -> None:  # noqa: F811
        created = make_position(db, title="Partial",
                                department="Original Dept")
        patched = service.patch_position(
            created["id"], {"department": "Updated Dept"})
        assert patched["title"] == "Partial"
        assert patched["department"] == "Updated Dept"


class TestDeletePosition:
    """DELETE /positions/{id}"""

    def test_delete_existing(self, service: PositionsService, db) -> None:  # noqa: F811
        created = make_position(db)
        service.delete_position(created["id"])
        with pytest.raises(NotFoundError):
            service.get_position(created["id"])

    def test_delete_nonexistent(self, service: PositionsService) -> None:
        with pytest.raises(NotFoundError):
            service.delete_position(9999)
