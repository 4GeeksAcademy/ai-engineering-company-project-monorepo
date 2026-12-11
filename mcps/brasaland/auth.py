"""Autenticacion OAuth 2.1 para Brasaland MCP."""

import os

from mcpauth import MCPAuth
from mcpauth.config import AuthServerType
from mcpauth.types import (
    ResourceServerConfig,
    ResourceServerMetadata,
)
from mcpauth.utils import fetch_server_config

from mcps.brasaland.permissions import TOOL_SCOPES


def build_auth():
    issuer = os.environ["MCP_AUTH_ISSUER"]
    resource = os.environ["MCP_RESOURCE_URL"]

    issuer_config = fetch_server_config(
        issuer,
        AuthServerType.OIDC,
    )

    return MCPAuth(
        protected_resources=[
            ResourceServerConfig(
                metadata=ResourceServerMetadata(
                    resource=resource,
                    authorization_servers=[issuer_config],
                    scopes_supported=sorted(
                        set(TOOL_SCOPES.values())
                    ),
                ),
                authorization_servers=[issuer_config],
            )
        ]
    )


def build_bearer_middleware(auth):
    resource = os.environ["MCP_RESOURCE_URL"]

    return auth.bearer_auth_middleware(
        "jwt",
        resource=resource,
        audience=resource,
    )


_auth = None


def get_auth():
    global _auth

    if _auth is None:
        _auth = build_auth()

    return _auth


def authorize_tool(tool_name):
    from mcps.brasaland.permissions import (
        require_permission,
        PermissionDenied,
    )

    info = get_auth().auth_info

    if info is None:
        raise PermissionDenied(
            "Autenticacion obligatoria."
        )

    scopes = info.scopes or []

    if isinstance(scopes, str):
        scopes = scopes.split()

    require_permission(tool_name, scopes)


import logging
from contextlib import contextmanager

logger = logging.getLogger("brasaland.mcp")


@contextmanager
def audited_tool(tool_name):
    client = "unknown"

    try:
        info = get_auth().auth_info

        if info is not None:
            client = info.client_id or info.subject

        authorize_tool(tool_name)
        yield

        logger.info(
            "tool=%s client=%s result=success",
            tool_name, client
        )

    except Exception as exc:
        logger.warning(
            "tool=%s client=%s result=%s",
            tool_name, client, type(exc).__name__
        )
        raise
