from mcpauth import MCPAuth
from mcpauth.config import AuthServerConfig, AuthServerType, AuthorizationServerMetadata
from starlette.testclient import TestClient

import server


def test_unauthenticated_challenge_advertises_public_resource_metadata(monkeypatch):
    resource = "https://demo-8100.app.github.dev/mcp"
    issuer = "https://identity.example/realm"
    auth_server = AuthServerConfig(
        type=AuthServerType.OIDC,
        metadata=AuthorizationServerMetadata(
            issuer=issuer,
            authorization_endpoint=f"{issuer}/authorize",
            token_endpoint=f"{issuer}/token",
            jwks_uri=f"{issuer}/jwks",
            response_types_supported=["code"],
            code_challenge_methods_supported=["S256"],
        ),
    )
    monkeypatch.setattr(server, "_mcp_auth_singleton", MCPAuth(server=auth_server))
    monkeypatch.setenv("MCP_RESOURCE_URL", resource)

    with TestClient(server.build_app()) as client:
        response = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == (
            'Bearer resource_metadata="https://demo-8100.app.github.dev/.well-known/oauth-protected-resource/mcp"'
        )
        metadata = client.get("/.well-known/oauth-protected-resource/mcp")
        assert metadata.status_code == 200
        assert metadata.json()["resource"] == resource
        assert metadata.json()["authorization_servers"] == [issuer]
