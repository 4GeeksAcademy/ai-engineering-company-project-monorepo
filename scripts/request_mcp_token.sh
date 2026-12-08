#!/usr/bin/env bash
set -euo pipefail

read -rp "Logto M2M Client ID: " LOGTO_CLIENT_ID
read -rsp "Logto M2M Client Secret: " LOGTO_CLIENT_SECRET
echo

ISSUER="${LOGTO_ISSUER:-https://flrs0i.logto.app/oidc}"
TOKEN_ENDPOINT="${LOGTO_TOKEN_ENDPOINT:-${ISSUER}/token}"
RESOURCE="${MCP_RESOURCE_URL:-https://ubiquitous-journey-4jx7p7j944x53jj96-8765.app.github.dev/mcp}"
SCOPES="${MCP_SCOPES:-incidents:read incidents:write inventory:read}"

curl -fsS -X POST "$TOKEN_ENDPOINT" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "grant_type=client_credentials" \
  --data-urlencode "client_id=$LOGTO_CLIENT_ID" \
  --data-urlencode "client_secret=$LOGTO_CLIENT_SECRET" \
  --data-urlencode "resource=$RESOURCE" \
  --data-urlencode "scope=$SCOPES"
