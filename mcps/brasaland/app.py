"""Aplicacion HTTP protegida del servidor MCP."""

from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.middleware import Middleware

from mcps.brasaland.auth import (
    get_auth,
    build_bearer_middleware,
)
from mcps.brasaland.server import mcp


def create_app():
    auth = get_auth()

    mcp_app = mcp.http_app(
        path="/",
        transport="streamable-http",
        stateless_http=True,
    )

    return Starlette(
        routes=[
            Mount(
                "/.well-known",
                app=auth.resource_metadata_router(),
            ),
            Mount(
                "/mcp",
                app=mcp_app,
                middleware=[
                    Middleware(
                        build_bearer_middleware(auth)
                    )
                ],
            ),
        ],
        lifespan=mcp_app.lifespan,
    )
