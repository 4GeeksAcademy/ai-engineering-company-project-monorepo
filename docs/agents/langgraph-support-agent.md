# LangGraph Support Agent Design

## Purpose

The HealthCore support agent makes the existing policy RAG flow observable as a compiled state graph. It is for patient-experience coordinators and grounded policy questions, not clinical patient data.

## State

`AgentState` contains:

- `question`: the current user question/continuation.
- `context`: payloads returned by RAG retrieval.
- `memory_facts`: at most 20 approved, user-scoped operational facts.
- `answer`: the final generated or no-context answer.
- `error`: a user-safe routing error.
- `trace`: ordered node observations.
- `memory_proposal`: an optional proposal validated before it is returned or checkpointed.

Full conversation history is intentionally absent. Persistent memory is a separate SQLite key/value store described in [agent-memory.md](./agent-memory.md); it is not appended as unbounded history and is never written to Qdrant.

## Nodes and transitions

1. `receive` trims and validates the question.
2. `retrieve` calls `data.pipelines.rag.retrieve(question)` directly.
3. `generate` calls the agent's structured generation function with retrieved chunks and bounded approved memory; one JSON-mode model call returns the answer and optional memory proposal.
4. `no_context` returns an honest refusal when no chunks survive the threshold.
5. `error` ends blank questions safely.
6. A valid memory proposal is presented in the same response and remains pending until explicit user confirmation. The next message resolves that proposal before normal routing; ambiguity rejects it by default.

Routing is conditional: blank questions go to `error`; retrieval with context goes to `generate`; retrieval with no context goes to `no_context`; explicit incident IDs route to the MCP status tool and use the same structured response/proposal call on successful results.

## Compilation and checkpointing

The graph is constructed and compiled at startup with `langgraph.checkpoint.memory.MemorySaver`. Every run uses a UUID `thread_id`, allowing `MemorySaver` checkpoints to be associated with the run. The endpoint exposes a trace and checkpoint summary through `GET /agent/traces/{run_id}`.

## Tracing

Each node appends `{node, produced}` to the trace state. The trace store retains the run ID, answer, error, and ordered trace in memory. It does not retain source messages. Memory audit rows use HMACs instead of raw user text. The trace store is development-only; production persistence requires an approved database and retention controls.

## Grounding

The graph never calls the monolithic RAG `query()` function. `retrieve()` remains a read-only knowledge operation; the agent performs structured response generation separately and does not write to the company knowledge collection.

## Error behavior

Node failures are logged only as broad failure categories and transformed into a generic HTTP 503. Generated and retrieved content is not returned as a raw database result.
