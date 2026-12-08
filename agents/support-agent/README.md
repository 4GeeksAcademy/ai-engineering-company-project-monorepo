# HealthCore Support Agent

This agent wraps the existing HealthCore RAG pipeline in an explicit LangGraph state machine.

## Responsibility

- Receive and validate a policy question.
- Call the existing `data.pipelines.rag.retrieve()` function without duplicating retrieval logic.
- Generate the answer and optional memory proposal in one structured model call for grounded RAG answers and successful MCP incident lookups.
- Return a no-context answer without forcing generation when retrieval finds no grounded chunks.
- Produce a run ID, ordered trace, and in-process checkpoint record.
- Read and propose user-scoped operational memory through a separate SQLite store; never write memory into Qdrant.

## Graph

The graph uses a bounded `AgentState` containing `question`, retrieved `context`, approved `memory_facts`, `answer`, optional validated `memory_proposal`, `error`, and `trace`. It does not store full conversation history. A question containing an explicit incident or ticket ID routes to `manage_incident_ticket`; other questions retain the existing RAG routing. Both successful paths use a single structured answer/proposal call. PHI-like questions and generated content are refused before they can be included in checkpoints or stored memory.

```text
START -> receive -> retrieve -> generate -> END
                  |             |
                  |             -> no_context -> END
                  -> mcp_incident -> END
                  -> error -> END
```

The compiled graph is created at module load and uses `MemorySaver` checkpointing keyed by `run_id`.

## API

- `POST /agent/query` accepts `{question, conversation_id?}` and returns `{run_id, conversation_id, answer, trace, memory_proposal}`.
- `GET /agent/traces/{run_id}` returns the stored trace and checkpoint summary.
- Neither endpoint exposes raw stack traces. Graph failures return a generic 503 message.

Both routes require the existing bearer-token authentication dependency.

`POST /agent/query` accepts an optional UUID `conversation_id`. Reuse it across turns; when omitted, the authenticated user's UUID is used as the stable conversation. The response includes `conversation_id` and `memory_proposal` (null when none is pending). If a proposal is valid, the agent asks for confirmation in the same response. The next message is classified explicitly as `approve memory`, `reject memory`, or `edit memory: <revised fact>`; ambiguity rejects the proposal before the message is handled normally. A continuation can follow the decision, for example `approve memory. What documents are needed?`.

The MCP incident branch uses `MCP_AGENT_URL` (the server's `/mcp` endpoint) and a separate, least-privilege OIDC access token from `MCP_AGENT_ACCESS_TOKEN`. Configure the token with `incidents:read` only; the user's HealthCore API bearer token is not forwarded to MCP. Without either setting, the branch returns a safe unavailable response. No direct Incidents Manager HTTP path is present in the agent.

## Safety

The agent uses only policy and procedure documents already approved for the RAG knowledge base. It must not retain patient identifiers, PHI, clinical notes, diagnoses, lab results, insurance identifiers, or medical-visit content. Input and generated proposals are screened before checkpointing, API response, or persistence. Memory is limited to recurring operational corrections, non-patient incident patterns, and operational presentation preferences. See [the agent-memory design and evidence](../../docs/agents/agent-memory.md). Claire Whitfield's compliance review is required before production use.

## Validation

```bash
uv run --project services/api python -m pytest tests/pipelines/test_agent.py services/api/tests/test_agent_endpoint.py
uv run --project services/api --extra test python -m pytest tests/pipelines/test_agent_memory.py services/api/tests/test_agent_endpoint.py
uv run --project services/api python -m pytest tests/pipelines/test_rag.py
```
