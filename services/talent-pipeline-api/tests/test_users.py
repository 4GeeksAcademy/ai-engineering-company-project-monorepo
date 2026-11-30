"""
Tests for the users domain — registration, login, user management.
"""

import pytest
from fastapi import HTTPException

from src.users.service import UsersService
from src.users.repository import UsersRepository
from src.common.exceptions import NotFoundError
from tests.conftest import make_user, db  # noqa: F401


@pytest.fixture
def service(db) -> UsersService:  # noqa: F811
    return UsersService(repository=UsersRepository(db=db))


class TestRegister:
    """POST /auth/register"""

    def test_register_success(self, service: UsersService) -> None:
        result = service.register(
            email="new@healthcore.com",
            password="secret123",
            display_name="New User",
            role="recruiter",
        )
        assert "access_token" in result
        assert result["token_type"] == "bearer"
        assert result["user"]["email"] == "new@healthcore.com"
        assert result["user"]["display_name"] == "New User"
        assert result["user"]["role"] == "recruiter"
        assert result["user"]["is_active"] is True
        assert "hashed_password" not in result["user"]

    def test_register_duplicate_email(self, service: UsersService) -> None:
        service.register(
            email="dup@healthcore.com",
            password="secret123",
            display_name="First",
        )
        with pytest.raises(HTTPException) as exc:
            service.register(
                email="dup@healthcore.com",
                password="other123",
                display_name="Second",
            )
        assert exc.value.status_code == 409
        assert "already registered" in exc.value.detail.lower()

    def test_register_case_insensitive_email(self, service: UsersService) -> None:
        service.register(
            email="CaseTest@healthcore.com",
            password="secret123",
            display_name="First",
        )
        # Same email, different case
        with pytest.raises(HTTPException) as exc:
            service.register(
                email="casetest@healthcore.com",
                password="secret123",
                display_name="Second",
            )
        assert exc.value.status_code == 409

    def test_register_default_role(self, service: UsersService) -> None:
        result = service.register(
            email="default@healthcore.com",
            password="secret123",
            display_name="Default Role",
        )
        assert result["user"]["role"] == "recruiter"


class TestLogin:
    """POST /auth/login"""

    def test_login_success(self, service: UsersService, db) -> None:  # noqa: F811
        service.register(
            email="login@healthcore.com",
            password="secret123",
            display_name="Login User",
        )
        result = service.login(
            email="login@healthcore.com", password="secret123")
        assert "access_token" in result
        assert result["user"]["email"] == "login@healthcore.com"

    def test_login_wrong_password(self, service: UsersService, db) -> None:  # noqa: F811
        service.register(
            email="wrongpw@healthcore.com",
            password="secret123",
            display_name="Wrong PW",
        )
        with pytest.raises(HTTPException) as exc:
            service.login(email="wrongpw@healthcore.com",
                          password="wrongpassword")
        assert exc.value.status_code == 401

    def test_login_nonexistent_email(self, service: UsersService) -> None:
        with pytest.raises(HTTPException) as exc:
            service.login(email="nobody@healthcore.com", password="secret123")
        assert exc.value.status_code == 401


class TestGetUser:
    """GET /auth/me"""

    def test_get_existing_user(self, service: UsersService, db) -> None:  # noqa: F811
        user = make_user(db, email="getme@healthcore.com")
        result = service.get_user(user["id"])
        assert result["email"] == "getme@healthcore.com"
        assert "hashed_password" not in result

    def test_get_nonexistent_user(self, service: UsersService) -> None:
        with pytest.raises(NotFoundError):
            service.get_user(9999)

    def test_get_user_strips_password(self, service: UsersService, db) -> None:  # noqa: F811
        user = make_user(db)
        result = service.get_user(user["id"])
        assert "hashed_password" not in result


class TestListUsers:
    """GET /users"""

    def test_list_users(self, service: UsersService, db) -> None:  # noqa: F811
        make_user(db, email="u1@test.com")
        make_user(db, email="u2@test.com")
        users = service.list_users()
        assert len(users) == 2

    def test_list_users_no_passwords(self, service: UsersService, db) -> None:  # noqa: F811
        make_user(db, email="pwcheck@test.com")
        users = service.list_users()
        for u in users:
            assert "hashed_password" not in u

    def test_list_users_empty(self, service: UsersService) -> None:
        assert service.list_users() == []


class TestDeleteUser:
    """DELETE /users/{id}"""

    def test_delete_user(self, service: UsersService, db) -> None:  # noqa: F811
        user = make_user(db)
        service.delete_user(user["id"])
        with pytest.raises(NotFoundError):
            service.get_user(user["id"])

    def test_delete_nonexistent(self, service: UsersService) -> None:
        with pytest.raises(NotFoundError):
            service.delete_user(9999)
