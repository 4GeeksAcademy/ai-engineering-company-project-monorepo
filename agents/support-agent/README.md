# HealthCore Support Agent

This agent wraps the existing HealthCore RAG pipeline in an explicit LangGraph state machine.

## Responsibility

- Receive and validate a policy question.
- Call the existing `data.pipelines.rag.retrieve()` function without duplicating retrieval logic.
- Call `data.pipelines.rag.generate_answer()` only when context is retrieved.
- Return a no-context answer without forcing generation when retrieval finds no grounded chunks.
- Produce a run ID, ordered trace, and in-process checkpoint record.

## Graph

The graph uses a minimal `AgentState` containing `question`, `context`, `answer`, `error`, and `trace` only. It does not store full conversation history. A question containing an explicit incident or ticket ID routes to the read-only `manage_incident_ticket` MCP operation; other questions retain the existing RAG routing.

```text
START -> receive -> retrieve -> generate -> END
                  |             |
                  |             -> no_context -> END
                  -> mcp_incident -> END
                  -> error -> END
```

The compiled graph is created at module load and uses `MemorySaver` checkpointing keyed by `run_id`.

## API

- `POST /agent/query` invokes the graph and returns `{run_id, answer, trace}`.
- `GET /agent/traces/{run_id}` returns the stored trace and checkpoint summary.
- Neither endpoint exposes raw stack traces. Graph failures return a generic 503 message.

Both routes require the existing bearer-token authentication dependency.

The MCP incident branch uses `MCP_AGENT_URL` (the server's `/mcp` endpoint) and a separate, least-privilege OIDC access token from `MCP_AGENT_ACCESS_TOKEN`. Configure the token with `incidents:read` only; the user's HealthCore API bearer token is not forwarded to MCP. Without either setting, the branch returns a safe unavailable response. No direct Incidents Manager HTTP path is present in the agent.

## Safety

The agent uses only policy and procedure documents already approved for the RAG knowledge base. It must not receive or log patient-identifying details or PHI. Existing RAG prompt constraints remain authoritative.

## Validation

```bash
uv run --project services/api python -m pytest tests/pipelines/test_agent.py services/api/tests/test_agent_endpoint.py
uv run --project services/api python -m pytest tests/pipelines/test_rag.py
```
