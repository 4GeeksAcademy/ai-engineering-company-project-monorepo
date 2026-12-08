# HealthCore Agent Memory

## Architecture

The support agent uses a separate SQLite key/value store at `services/api/data/agent_memory.sqlite3` (override with `AGENT_MEMORY_DB_PATH`). The database file is restricted to owner read/write permissions. It stores only a small, user-scoped set of approved facts under stable keys. Exact-key replacement and bounded retrieval are a better fit than semantic/vector search or a knowledge graph: this agent needs a few explicit operational corrections and preferences, not fuzzy retrieval over an expanding history. SQLite is the local milestone backend; a shared production backend and deployment topology are **Not specified** and require review.

The store is separate from `healthcore_knowledge`. Company Qdrant collections remain read-only RAG sources. The agent reads approved memory through `AgentMemoryStore.read()` and can write only through `propose()` followed by explicit `resolve_pending()` approval.

## Design decisions

- **Memory type:** bounded semantic key/value facts, not episodic chat history, vectors, or a knowledge graph. Each fact has a stable key, type, and owner; the agent needs exact operational corrections and preferences, not fuzzy conversation recall.
- **Poisoning controls:** user input is only a proposal, never a write. The agent validates the schema, operational criteria, and patient-data rules before showing it; an explicit owner decision is required to persist. Approved facts are included to the model as untrusted operational context and cannot override company policy. User-scoped ownership prevents one account from reading another account's facts.
- **No multi-agent design:** the existing support agent returns its answer and optional proposal in one structured completion. Deterministic validation, confirmation classification, and SQLite persistence are steps in the same graph/request lifecycle; a second agent would add no independent capability or review boundary.
- **Forgetting:** facts expire after 90 days; only the 20 most recently updated facts per owner remain, and an approved fact with an existing key replaces the old value. Pending proposals expire after 24 hours and are audited as rejected.
- **Never-store boundary:** HealthCore's HIPAA/UK GDPR restriction is non-negotiable. Obvious patient identifiers and clinical/visit markers are blocked before checkpointing, and generated proposals are screened before response or persistence. This deterministic screen is defense in depth, not a guarantee of regulatory compliance; production use requires Compliance review.

## Memory policy

Allowed facts, matching the [HealthCore memory briefing](https://github.com/4GeeksAcademy/ai-engineering-syllabus/tree/main/content/contexts/08-agent-engineering/memory):

- Recurring clinic operational corrections, such as a front-desk or referral procedure change.
- Non-patient incident patterns, such as a recurring system failure cause.
- A clinical or administrative staff member's preference for operational information presentation.

Never store patient identifiers, PHI, clinical notes, diagnoses, lab results, insurance identifiers, visit content, or combinations that could re-identify a patient. The boundary applies even when the user explicitly asks to remember the content. The deterministic screening runs before a proposal is returned or committed; a blocked request gets a clear refusal and an audit event containing only HMACs and reason codes. The raw originating message is never stored in memory or audit rows.

Three interactions that must not create proposals:

1. `What's this week's no-show rate?` is a one-off query answered from current tools/data.
2. `Thanks, that settles my report.` is a conversation closing.
3. `Translate this one-time summary into English.` is not a recurring correction or preference.

`Patient Johnson cancelled tomorrow's appointment, note that down.` is explicitly refused and blocked as patient data, not silently ignored.

## Proposal and confirmation flow

1. `/agent/query` authenticates the user and derives the memory owner from the user's stable UUID. A client may supply a UUID `conversation_id`; if omitted, the user's UUID is the stable conversation ID.
2. Before routing a new message, the agent checks for the user's sole unresolved proposal. The message is classified with explicit command patterns, never a fuzzy `"yes" in text` check.
3. An explicit approval or safe edit writes/updates the fact; explicit rejection discards it. An unclear reply discards the pending proposal by default, then the same message continues through normal RAG/MCP routing. Approval/rejection can include a continuation, e.g. `approve memory. What documents are needed?`.
4. With no pending proposal, the graph retrieves policy context as before. If grounded context exists, one JSON-mode model call returns both the answer and optional `memory_proposal`. No second model or agent is used.
5. Before any proposal is shown, the deterministic schema and HealthCore privacy validator checks its key, fact, reason, and source message. A valid proposal is stored as pending and included in that response with explicit confirmation instructions. It is not an active memory fact until the user's decision is classified.

## Audit and cleanup

Audit rows record the owner UUID, conversation UUID, event type, decision, reason code, key/type when safe, timestamp, and HMACs of the source/proposal. Raw user text and rejected PHI are not written. Audit retention is **Not specified** by the company briefing; the local milestone store currently retains audit rows for traceability. A production retention period must be approved by Compliance.

Approved facts expire after 90 days, are capped at 20 per user, and are consolidated by stable key (a new approved fact with an existing key replaces the old value). The least recently updated facts are removed when the cap is exceeded. Pending proposals expire after 24 hours; expiry removes the pending item and adds a `pending_expired` rejection audit event.

## Evidence

The integration tests use a deterministic fake model response and temporary SQLite databases, so they prove state transitions without sending test data to an external model:

- **Approved cycle:** the Manchester referral correction is proposed but absent from active memory; explicit approval persists it, and a later call receives it as bounded operational context.
- **Rejected cycle:** the same kind of proposal is explicitly rejected; the following request continues normally and active memory remains empty.
- **Ambiguous cycle:** a new topic arrives without a clear decision; the proposal is rejected by default before normal routing continues.
- **PHI cycle:** a synthetic patient-named request is blocked before RAG/model invocation, the user sees an explicit refusal, and the raw text is absent from the SQLite file.
- **Edited cycle:** safe edits are persisted only after explicit confirmation; an edit containing patient-identifying text is rejected and not stored.

Run the focused tests:

```bash
uv run --project services/api --extra test python -m pytest tests/pipelines/test_agent_memory.py tests/pipelines/test_agent.py services/api/tests/test_agent_endpoint.py
```

Claire Whitfield's compliance approval is required before production deployment. SQLite multi-process sharing, audit retention, backup, and deletion policy are **Not specified** for production.
