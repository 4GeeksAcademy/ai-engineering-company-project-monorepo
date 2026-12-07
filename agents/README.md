# `agents` folder

This folder contains the monorepo’s **AI agents** (assistants, internal copilots, support/operations agents, etc.) built as part of the cross-functional AI Engineering milestones.

Each subfolder under `agents/` should represent **one concrete agent** (for example `support-agent`, `onboarding-agent`, `sales-assistant`) with its own documentation: goal, capabilities, knowledge/memory sources, available tools, and how to test it.

- **Main purpose**: centralize reusable agent development for the company in one monorepo.
- **Recommendation**: maintain a catalog of agents here as they are created and link to each agent’s README.

## Agent catalog

- [`support-agent/`](./support-agent/) — compiled LangGraph policy-support flow that reuses the HealthCore RAG retrieval and generation functions, records ordered traces and checkpoints, and exposes authenticated FastAPI/query-trace routes.

> _Spanish version: [README.es.md](./README.es.md)._
