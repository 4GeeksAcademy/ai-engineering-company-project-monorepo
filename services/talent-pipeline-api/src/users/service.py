"""Users service — business-logic layer.

Handles registration, login, and user management.
Passwords are hashed with bcrypt; tokens are JWT.
"""

from typing import Any

from fastapi import HTTPException, status

from src.common.auth import create_access_token, hash_password, verify_password
from src.common.exceptions import NotFoundError
from src.users.repository import UsersRepository


class UsersService:
    """Business-logic service for user operations."""

    def __init__(self, repository: UsersRepository | None = None) -> None:
        self._repo = repository or UsersRepository()

    def register(self, email: str, password: str, display_name: str, role: str = "recruiter") -> dict[str, Any]:
        """Register a new user. Returns a dict with token and user info."""
        existing = self._repo.get_by_email(email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )

        hashed = hash_password(password)
        record = {
            "email": email,
            "display_name": display_name,
            "role": role,
            "hashed_password": hashed,
            "is_active": True,
        }
        user = self._repo.create(record)

        token = create_access_token({
            "sub": user["id"],
            "email": user["email"],
            "display_name": user["display_name"],
            "role": user["role"],
        })

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "display_name": user["display_name"],
                "role": user["role"],
                "is_active": user["is_active"],
                "created_at": user.get("created_at"),
            },
        }

    def login(self, email: str, password: str) -> dict[str, Any]:
        """Authenticate a user and return a token."""
        user = self._repo.get_by_email(email)
        if user is None or not verify_password(password, user["hashed_password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        token = create_access_token({
            "sub": user["id"],
            "email": user["email"],
            "display_name": user["display_name"],
            "role": user["role"],
        })

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "display_name": user["display_name"],
                "role": user["role"],
                "is_active": user["is_active"],
                "created_at": user.get("created_at"),
            },
        }

    def get_user(self, user_id: int) -> dict[str, Any]:
        """Return a user or raise ``NotFoundError`` if missing."""
        user = self._repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User", user_id)
        # Strip password from the response
        return {k: v for k, v in user.items() if k != "hashed_password"}

    def list_users(self) -> list[dict[str, Any]]:
        """Return all users (without passwords)."""
        users = self._repo.list_all()
        return [
            {k: v for k, v in u.items() if k != "hashed_password"}
            for u in users
        ]

    def delete_user(self, user_id: int) -> None:
        """Delete a user. Raises ``NotFoundError`` if missing."""
        if not self._repo.delete(user_id):
            raise NotFoundError("User", user_id)
