from __future__ import annotations

import json
import logging
import os
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import httpx
from mcpauth import MCPAuth
from mcpauth.config import AuthServerType
from mcpauth.types import AuthInfo
from mcpauth.utils import fetch_server_config
from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route


LOGGER = logging.getLogger("healthcore.mcp")
INCIDENT_READ_SCOPE = "incidents:read"
INCIDENT_WRITE_SCOPE = "incidents:write"
INVENTORY_READ_SCOPE = "inventory:read"
RESOURCE_SCOPES = [INCIDENT_READ_SCOPE,
                   INCIDENT_WRITE_SCOPE, INVENTORY_READ_SCOPE]


@dataclass(frozen=True)
class Settings:
    auth_issuer: str
    auth_audience: str
    resource_url: str
    api_base_url: str
    api_token: str
    api_timeout_seconds: float = 5.0

    @classmethod
    def from_env(cls) -> Settings:
        required = {
            "MCP_AUTH_ISSUER": os.getenv("MCP_AUTH_ISSUER"),
            "MCP_AUTH_AUDIENCE": os.getenv("MCP_AUTH_AUDIENCE"),
            "MCP_RESOURCE_URL": os.getenv("MCP_RESOURCE_URL"),
            "HEALTHCORE_API_TOKEN": os.getenv("HEALTHCORE_API_TOKEN"),
        }
        missing = [key for key, value in required.items() if not value]
        if missing:
            raise RuntimeError(
                f"Missing required MCP configuration: {', '.join(missing)}")
        return cls(
            auth_issuer=required["MCP_AUTH_ISSUER"] or "",
            auth_audience=required["MCP_AUTH_AUDIENCE"] or "",
            resource_url=required["MCP_RESOURCE_URL"] or "",
            api_base_url=os.getenv("HEALTHCORE_API_URL",
                                   "http://127.0.0.1:8000").rstrip("/"),
            api_token=required["HEALTHCORE_API_TOKEN"] or "",
            api_timeout_seconds=float(
                os.getenv("HEALTHCORE_API_TIMEOUT_SECONDS", "5")),
        )


class CompanyApi:
    def __init__(
        self,
        base_url: str,
        api_token: str,
        timeout_seconds: float,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_token = api_token
        self._client = httpx.Client(
            timeout=timeout_seconds, transport=transport)

    def close(self) -> None:
        self._client.close()

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        try:
            response = self._client.request(
                method,
                f"{self._base_url}{path}",
                headers={"Authorization": f"Bearer {self._api_token}"},
                json=payload,
            )
            response.raise_for_status()
            return response.json() if response.content else None
        except httpx.TimeoutException:
            return {"error_code": "UPSTREAM_TIMEOUT", "message": "HealthCore API timed out."}
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 404:
                code, message = "RESOURCE_NOT_FOUND", "The requested HealthCore record was not found."
            elif error.response.status_code in {400, 409}:
                code, message = "LIFECYCLE_CONFLICT", "The requested operation conflicts with the record lifecycle."
            elif error.response.status_code == 422:
                code, message = "VALIDATION_ERROR", "The HealthCore API rejected one or more input fields."
            elif error.response.status_code in {401, 403}:
                code, message = "UPSTREAM_AUTH_ERROR", "The MCP service could not authenticate to the HealthCore API."
            else:
                code, message = "UPSTREAM_ERROR", "The HealthCore API could not complete the request."
            return {"error_code": code, "message": message}
        except httpx.RequestError:
            return {"error_code": "UPSTREAM_ERROR", "message": "The HealthCore API is unavailable."}


def _safe_incident(incident: dict[str, Any]) -> dict[str, Any]:
    fields = ("id", "status", "category", "branch",
              "origin", "created_at", "updated_at")
    return {field: incident[field] for field in fields if field in incident}


def _write_invocation_log(client_id: str, tool: str, result: str, started_at: float) -> None:
    LOGGER.info(json.dumps({
        "client_id": client_id,
        "tool": tool,
        "result": result,
        "duration_ms": round((time.perf_counter() - started_at) * 1000),
    }, separators=(",", ":")))


def _client_id(auth_info: AuthInfo | None) -> str:
    return auth_info.client_id if auth_info and auth_info.client_id else "unknown"


def _has_scope(auth_info: AuthInfo | None, scope: str) -> bool:
    return bool(auth_info and scope in (auth_info.scopes or []))


def _authorization_error(scope: str) -> dict[str, str]:
    return {
        "error_code": "AUTHORIZATION_INSUFFICIENT_SCOPE",
        "message": f"This operation requires the {scope} scope.",
    }


class CompanyTools:
    def __init__(self, api: CompanyApi) -> None:
        self.api = api

    def _invoke(self, name: str, auth_info: AuthInfo | None, operation) -> dict[str, Any]:
        started_at = time.perf_counter()
        result: dict[str, Any]
        try:
            result = operation()
            return result
        finally:
            code = result.get(
                "error_code", "success") if "result" in locals() else "error"
            _write_invocation_log(_client_id(auth_info),
                                  name, code, started_at)

    def manage_incident_ticket(
        self,
        auth_info: AuthInfo | None,
        *,
        action: str,
        incident_id: int | None = None,
        title: str | None = None,
        description: str | None = None,
        category: str | None = None,
        branch: str | None = None,
        origin: str | None = None,
        is_critical: bool = False,
        status: str | None = None,
        corrective_action: str | None = None,
    ) -> dict[str, Any]:
        def operation() -> dict[str, Any]:
            if action not in {"create", "update", "get_status"}:
                return {"error_code": "VALIDATION_ERROR", "message": "action must be create, update, or get_status."}
            if action == "get_status":
                if not _has_scope(auth_info, INCIDENT_READ_SCOPE):
                    return _authorization_error(INCIDENT_READ_SCOPE)
                if incident_id is None or incident_id <= 0:
                    return {"error_code": "VALIDATION_ERROR", "message": "A positive incident_id is required."}
                incident = self.api.request(
                    "GET", f"/api/incident-manager/incidents/{incident_id}")
                return incident if "error_code" in incident else _safe_incident(incident)
            if not _has_scope(auth_info, INCIDENT_WRITE_SCOPE):
                return _authorization_error(INCIDENT_WRITE_SCOPE)
            if action == "create":
                if not all((title, description, category, branch, origin)):
                    return {"error_code": "VALIDATION_ERROR", "message": "title, description, category, branch, and origin are required for create."}
                payload = {
                    "title": title,
                    "description": description,
                    "category": category,
                    "branch": branch,
                    "origin": origin,
                    "is_critical": is_critical,
                }
                incident = self.api.request(
                    "POST", "/api/incident-manager/incidents", payload)
                return incident if "error_code" in incident else _safe_incident(incident)
            if incident_id is None or incident_id <= 0 or not status:
                return {"error_code": "VALIDATION_ERROR", "message": "A positive incident_id and target status are required for update."}
            payload = {"status": status}
            if corrective_action is not None:
                payload["corrective_action"] = corrective_action
            incident = self.api.request(
                "PATCH",
                f"/api/incident-manager/incidents/{incident_id}/status",
                payload,
            )
            return incident if "error_code" in incident else _safe_incident(incident)

        return self._invoke("manage_incident_ticket", auth_info, operation)

    def query_inventory(
        self,
        auth_info: AuthInfo | None,
        *,
        action: str = "query",
        product_id: int | None = None,
        sku: str | None = None,
        country: str | None = None,
        category: str | None = None,
        quantity: int | None = None,
        new_stock: int | None = None,
        operation: str | None = None,
    ) -> dict[str, Any]:
        def query() -> dict[str, Any]:
            requested_action = action.strip().casefold() if action else "query"
            has_write_input = bool(operation and operation.strip()) or any(
                value not in (None, 0) for value in (quantity, new_stock)
            )
            if requested_action != "query" or has_write_input:
                return {
                    "error_code": "INVENTORY_WRITE_FORBIDDEN",
                    "message": "Inventory access is read-only. Write operations are not permitted on this MCP server.",
                    "tool": "query_inventory",
                }
            if not _has_scope(auth_info, INVENTORY_READ_SCOPE):
                return _authorization_error(INVENTORY_READ_SCOPE)
            if product_id is not None and product_id <= 0:
                return {"error_code": "VALIDATION_ERROR", "message": "product_id must be positive."}
            path = f"/inventory/products/{product_id}" if product_id is not None else "/inventory/products"
            products = self.api.request("GET", path)
            if isinstance(products, dict) and "error_code" in products:
                return products
            if isinstance(products, dict):
                products = [products]
            sku_filter = sku.strip().casefold() if sku and sku.strip() else None
            country_filter = country.strip().upper() if country and country.strip() else None
            category_filter = category.strip().casefold(
            ) if category and category.strip() else None
            filtered = [
                product for product in products
                if (sku_filter is None or product.get("sku", "").casefold() == sku_filter)
                and (country_filter is None or product.get("country") == country_filter)
                and (category_filter is None or product.get("category", "").casefold() == category_filter)
            ]
            return {"products": filtered}

        return self._invoke("query_inventory", auth_info, query)


class AuthErrorCodeMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, metadata_url: str) -> None:
        super().__init__(app)
        self.metadata_url = metadata_url

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        if response.status_code not in {401, 403}:
            return response
        missing_token = not request.headers.get(
            "authorization", "").lower().startswith("bearer ")
        code = "AUTH_MISSING_TOKEN" if missing_token else "AUTH_INVALID_TOKEN"
        message = "A valid OAuth bearer token is required." if missing_token else "The OAuth bearer token is invalid or expired."
        headers = {}
        if authenticate := response.headers.get("www-authenticate"):
            headers["WWW-Authenticate"] = authenticate
        else:
            headers["WWW-Authenticate"] = f'Bearer resource_metadata="{self.metadata_url}"'
        return JSONResponse({"error_code": code, "message": message}, status_code=response.status_code, headers=headers)


def _protected_resource_metadata(settings: Settings):
    async def endpoint(_request: Request) -> JSONResponse:
        return JSONResponse({
            "resource": settings.resource_url,
            "authorization_servers": [settings.auth_issuer],
            "scopes_supported": RESOURCE_SCOPES,
            "bearer_methods_supported": ["header"],
        })

    return endpoint


def create_app(settings: Settings | None = None, auth: MCPAuth | None = None) -> Starlette:
    settings = settings or Settings.from_env()
    auth = auth or MCPAuth(server=fetch_server_config(
        settings.auth_issuer, AuthServerType.OIDC))
    api = CompanyApi(
        settings.api_base_url,
        settings.api_token,
        settings.api_timeout_seconds,
    )
    tools = CompanyTools(api)
    mcp = FastMCP("HealthCore Company Tools")

    @mcp.tool()
    def manage_incident_ticket(
        action: str,
        incident_id: int | None = None,
        title: str | None = None,
        description: str | None = None,
        category: str | None = None,
        branch: str | None = None,
        origin: str | None = None,
        is_critical: bool = False,
        status: str | None = None,
        corrective_action: str | None = None,
    ) -> dict[str, Any]:
        """Create an incident, update its lifecycle status, or retrieve its status. Requires incidents:write for create/update and incidents:read for get_status. Do not include patient-identifying information in incident text."""
        return tools.manage_incident_ticket(
            auth.auth_info,
            action=action,
            incident_id=incident_id,
            title=title,
            description=description,
            category=category,
            branch=branch,
            origin=origin,
            is_critical=is_critical,
            status=status,
            corrective_action=corrective_action,
        )

    @mcp.tool()
    def query_inventory(
        action: str = "query",
        product_id: int | None = None,
        sku: str | None = None,
        country: str | None = None,
        category: str | None = None,
        quantity: int | None = None,
        new_stock: int | None = None,
        operation: str | None = None,
    ) -> dict[str, Any]:
        """Read product and stock summaries only. Write attempts are explicitly rejected; requires inventory:read."""
        return tools.query_inventory(
            auth.auth_info,
            action=action,
            product_id=product_id,
            sku=sku,
            country=country,
            category=category,
            quantity=quantity,
            new_stock=new_stock,
            operation=operation,
        )

    @asynccontextmanager
    async def lifespan(_app: Starlette):
        async with mcp.session_manager.run():
            try:
                yield
            finally:
                api.close()

    bearer_auth = auth.bearer_auth_middleware(
        "jwt",
        audience=settings.auth_audience,
        show_error_details=False,
    )
    secured_mcp = Starlette(
        routes=[Mount("/", app=mcp.streamable_http_app(),
                      middleware=[Middleware(bearer_auth)])],
    )
    protected_mcp = AuthErrorCodeMiddleware(
        secured_mcp,
        metadata_url=f"{settings.resource_url.rsplit('/mcp', 1)[0]}/.well-known/oauth-protected-resource",
    )
    return Starlette(
        routes=[
            Route(
                "/.well-known/oauth-protected-resource",
                _protected_resource_metadata(settings),
                methods=["GET"],
            ),
            Mount("/", app=protected_mcp),
        ],
        lifespan=lifespan,
    )
