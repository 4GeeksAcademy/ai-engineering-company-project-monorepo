# `scripts` folder

This folder contains **helper scripts** for the monorepo: development automation, maintenance utilities, repetitive tasks (setup, lint, migrations, data generation, etc.), and internal tooling.

- **Main purpose**: group support tools that do not belong to a specific app, agent, or pipeline but make the team’s work easier.
- **Recommendation**: document each script (what it does, parameters, requirements, usage examples) and keep them reproducible (and safe) across environments.

> _Spanish version: [README.es.md](./README.es.md)._

## MCP demo: `mcp-demo.py`

The demo requires Docker, `uv`, and the API and MCP Python environments. From the repository root:

```bash
uv run --project mcps/incidents-inventory-mcp python scripts/mcp-demo.py start
uv run --project mcps/incidents-inventory-mcp python scripts/mcp-demo.py check
```

`start` provisions local Keycloak and demo data, starts the API and MCP server, and checks the local connection. `check` requires a Codespace with port 8100 **public**: it obtains demo tokens automatically and runs an automated HTTP acceptance test against the public URL. It prints a Markdown table and exits with code 1 if any check fails. Each run creates and modifies a persistent test incident in the demo database; tokens and secrets are not printed. Metadata is fetched only when the server advertises a URL on the same public origin in `WWW-Authenticate`.
