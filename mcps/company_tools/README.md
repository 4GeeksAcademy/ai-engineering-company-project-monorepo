# HealthCore Company Tools MCP Server

This standalone Streamable HTTP MCP server exposes the existing HealthCore Incidents Manager and medical-supply inventory API. It uses FastMCP from the official MCP Python SDK and MCP Auth for OIDC bearer-token validation; it does not use FastMCP's built-in auth.

## Tools

| Tool                     | Purpose                                                                                         | Required scope                                                          |
| ------------------------ | ----------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `manage_incident_ticket` | Create an incident, update status through the lifecycle endpoint, or retrieve a status summary. | `incidents:write` for create/update; `incidents:read` for status lookup |
| `query_inventory`        | Read product and stock summaries; filters by product ID, SKU, country, or category.             | `inventory:read`                                                        |

Inventory modifications are rejected with `INVENTORY_WRITE_FORBIDDEN` before any API request when a non-`query` action or non-empty write-oriented input is supplied. Empty optional filters are treated as unset; zero/empty write-form defaults are ignored. Incident status changes call `PATCH /api/incident-manager/incidents/{id}/status`; the API remains responsible for lifecycle validation and audit events. Responses omit incident description, corrective action, and actor identifiers. Invocation logs include client, tool, result, and duration only; free-text incident fields and bearer tokens are not logged.

The API currently authenticates with HealthCore's internal account JWT, while this server's MCP clients authenticate with OAuth/OIDC. Configure `HEALTHCORE_API_TOKEN` as a separate backend credential; do not forward the MCP access token to the API. The API has authenticated-only authorization today, so least privilege is enforced at the MCP tool and scope boundary. Fine-grained API-side roles are not specified.

## Configuration

Set these values in the server process environment. No issuer, audience, URL, credential, or public tunnel URL is committed here.

| Variable                         | Required | Meaning                                                             |
| -------------------------------- | -------- | ------------------------------------------------------------------- |
| `MCP_AUTH_ISSUER`                | Yes      | OAuth 2.1 / OIDC issuer URL used for discovery and JWT validation.  |
| `MCP_AUTH_AUDIENCE`              | Yes      | Audience expected in access tokens.                                 |
| `MCP_RESOURCE_URL`               | Yes      | Full externally reachable MCP resource URL, including `/mcp`.       |
| `HEALTHCORE_API_TOKEN`           | Yes      | Separate bearer credential accepted by the existing HealthCore API. |
| `HEALTHCORE_API_URL`             | No       | API base URL; defaults to `http://127.0.0.1:8000`.                  |
| `HEALTHCORE_API_TIMEOUT_SECONDS` | No       | Per-request timeout; defaults to 5 seconds.                         |

The OIDC provider must issue the three scopes shown above. The provider, client registration, token issuance process, and production credential provisioning are **Not specified** by this repository and must be configured by the operator.

## Run locally

Install the API project's locked dependencies, configure the required environment variables, and start the API with a test-only HealthCore account token:

```bash
uv sync --project services/api
uv run --project services/api uvicorn mcps.company_tools.server:create_app --factory --host 0.0.0.0 --port 8765
```

The MCP endpoint is `/mcp`. The Protected Resource Metadata endpoint is `/.well-known/oauth-protected-resource`. Use Streamable HTTP because this server is intended for both the LangGraph service and external MCP clients; the issuer and public resource URL must be reachable by clients. Do not make a local development server public without an approved Codespaces port-forward and test credential.

## Run with Docker Compose

Set the external values in the root environment or `.env`, then start the stack:

```bash
export MCP_AUTH_AUDIENCE="https://ubiquitous-journey-4jx7p7j944x53jj96-8765.app.github.dev/mcp"
export MCP_RESOURCE_URL="$MCP_AUTH_AUDIENCE"
export HEALTHCORE_API_TOKEN="<valid HealthCore backend bearer token>"
docker compose up --build api mcp
```

The MCP container calls the API over the Compose network at `http://api:8000`. Port `8765` is host-mapped for public Codespaces forwarding. Never commit `HEALTHCORE_API_TOKEN` or MCP OAuth credentials.

## Request a Logto M2M access token

Run the helper and enter the M2M Client ID and Secret only when prompted:

```bash
bash scripts/request_mcp_token.sh
```

The script returns Logto's JSON token response. Supply the returned `access_token` to an MCP client as `Authorization: Bearer <access_token>`.

## Live MCP Playground checklist

After authentication, run these flows:

- `query_inventory` with `action=query` and one optional filter.
- `manage_incident_ticket` with `action=get_status` and an existing incident ID.
- `query_inventory` with `action=update` or a non-empty write-oriented field; expect `INVENTORY_WRITE_FORBIDDEN`.
- A valid incident lifecycle update through `manage_incident_ticket`.
- An authenticated request with no required scope; expect `AUTHORIZATION_INSUFFICIENT_SCOPE`.

## Error codes

`AUTH_MISSING_TOKEN` and `AUTH_INVALID_TOKEN` are returned for missing or invalid OAuth bearer credentials. `AUTHORIZATION_INSUFFICIENT_SCOPE` marks a valid token without the required tool scope. `VALIDATION_ERROR`, `LIFECYCLE_CONFLICT`, `RESOURCE_NOT_FOUND`, `UPSTREAM_TIMEOUT`, `UPSTREAM_AUTH_ERROR`, and `UPSTREAM_ERROR` distinguish input, domain, and service failures. Inventory write attempts return `INVENTORY_WRITE_FORBIDDEN`.

## Validation

Run the focused tool contract tests from the repository root:

```bash
uv run --project services/api --extra test python -m pytest tests/mcps/test_company_tools.py
```
