"""Thin httpx client to the real FastAPI backend's /api/v1 REST endpoints.

One request, one explicit outcome, no retries — mirrors
services/api/app/services/rag_agent/tools/contracts.py's timeout
convention. Authenticates as a dedicated backend service account (see
docs/designs/mcp-server.md §1.1), caching its HS256 JWT and re-logging-in
once it is close to expiring.
"""

from __future__ import annotations

import os
import time

import httpx

BACKEND_BASE_URL = os.environ.get("MCP_BACKEND_BASE_URL", "http://localhost:8000/api/v1")
MCP_TOOL_TIMEOUT_SECONDS = float(os.environ.get("MCP_TOOL_TIMEOUT_SECONDS", "5"))
# Re-login a safety margin before the real backend JWT expires
# (ACCESS_TOKEN_EXPIRE_MINUTES, default 30 — app/core/config.py) rather than
# waiting for a 401 to discover it's stale.
_TOKEN_REFRESH_MARGIN_SECONDS = 60


class BackendError(Exception):
    """Raised for anything the caller must map to outcome='error'/'timeout'."""


class BackendClient:
    def __init__(self) -> None:
        self._client = httpx.AsyncClient(base_url=BACKEND_BASE_URL, timeout=MCP_TOOL_TIMEOUT_SECONDS)
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    async def _ensure_token(self) -> str:
        if self._token is not None and time.monotonic() < self._token_expires_at:
            return self._token

        email = os.environ["MCP_BACKEND_SERVICE_EMAIL"]
        password = os.environ["MCP_BACKEND_SERVICE_PASSWORD"]
        try:
            response = await self._client.post(
                "/auth/login", json={"email": email, "password": password}
            )
        except httpx.TimeoutException as exc:
            raise BackendError("timeout") from exc
        except httpx.HTTPError as exc:
            raise BackendError("error") from exc

        if response.status_code != 200:
            # Never logged with the password; the backend never echoes it.
            raise BackendError(f"service account login failed with status {response.status_code}")

        body = response.json()
        self._token = body["data"]["access_token"]
        # app/core/config.py:ACCESS_TOKEN_EXPIRE_MINUTES defaults to 30.
        expire_minutes = float(os.environ.get("MCP_BACKEND_TOKEN_TTL_MINUTES", "30"))
        self._token_expires_at = time.monotonic() + expire_minutes * 60 - _TOKEN_REFRESH_MARGIN_SECONDS
        return self._token

    async def request(
        self,
        method: str,
        path: str,
        *,
        json: dict | None = None,
        params: dict | None = None,
    ) -> httpx.Response:
        token = await self._ensure_token()
        headers = {"Authorization": f"Bearer {token}"}
        try:
            return await self._client.request(
                method, path, json=json, params=params, headers=headers
            )
        except httpx.TimeoutException as exc:
            raise BackendError("timeout") from exc
        except httpx.HTTPError as exc:
            raise BackendError("error") from exc

    async def aclose(self) -> None:
        await self._client.aclose()


# Module-level singleton — every tool module imports and calls this one
# instance, so there is exactly one connection pool / cached token per
# server process (mirrors app.services.incidents' own module-level `engine`
# pattern: tools must reference THIS module's bound name, not re-import
# httpx themselves).
client = BackendClient()
