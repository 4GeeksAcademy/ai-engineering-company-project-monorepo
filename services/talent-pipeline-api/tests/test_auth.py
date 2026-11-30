"""
Tests for the password hashing and JWT token utilities.
"""

import time
from datetime import timedelta

import pytest
from jose import jwt

from src.common.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from src.common.settings import settings


class TestPasswordHashing:
    """Password hashing and verification."""

    def test_hash_and_verify(self) -> None:
        hashed = hash_password("my-password")
        assert hashed != "my-password"
        assert hashed.startswith("$2b$")  # bcrypt prefix
        assert verify_password("my-password", hashed) is True

    def test_verify_wrong_password(self) -> None:
        hashed = hash_password("correct-password")
        assert verify_password("wrong-password", hashed) is False

    def test_verify_empty_password(self) -> None:
        hashed = hash_password("")
        assert verify_password("", hashed) is True
        assert verify_password("x", hashed) is False

    def test_different_hashes_per_call(self) -> None:
        """Bcrypt salts ensure each hash is unique."""
        h1 = hash_password("same")
        h2 = hash_password("same")
        assert h1 != h2
        assert verify_password("same", h1) is True
        assert verify_password("same", h2) is True


class TestJWTTokens:
    """JWT creation and decoding."""

    def test_create_and_decode(self) -> None:
        token = create_access_token({"sub": 1, "email": "a@b.com"})
        payload = decode_access_token(token)
        assert payload["sub"] == "1"  # stringified per JWT standard
        assert payload["email"] == "a@b.com"
        assert "exp" in payload

    def test_decode_invalid_token(self) -> None:
        with pytest.raises(Exception):
            decode_access_token("not.a.token")

    def test_decode_expired_token(self) -> None:
        # Create a token that's already expired
        token = create_access_token(
            {"sub": 1},
            expires_delta=timedelta(seconds=-1),
        )
        with pytest.raises(Exception):
            decode_access_token(token)

    def test_token_contains_expected_claims(self) -> None:
        claims = {
            "sub": 42,
            "email": "admin@healthcore.com",
            "display_name": "Admin",
            "role": "admin",
        }
        token = create_access_token(claims)
        decoded = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        assert decoded["sub"] == "42"
        assert decoded["email"] == "admin@healthcore.com"
        assert decoded["display_name"] == "Admin"
        assert decoded["role"] == "admin"
        assert "exp" in decoded
        # Ensure expiry is in the future
        assert decoded["exp"] > time.time()

    def test_token_without_sub(self) -> None:
        """Tokens without a 'sub' claim should still decode."""
        token = create_access_token({"email": "a@b.com"})
        payload = decode_access_token(token)
        assert payload.get("sub") is None
        assert payload["email"] == "a@b.com"

    def test_token_expiry_delta(self) -> None:
        from datetime import timedelta

        token = create_access_token(
            {"sub": 1}, expires_delta=timedelta(hours=1))
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        assert "exp" in payload
