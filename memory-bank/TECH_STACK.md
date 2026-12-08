# HealthCore Technology Inventory

Purpose: track technology present in this repository and additions over time.

## Current Baseline

- Documentation-first monorepo structure for AI Engineering milestones.
- TypeScript shared package scaffold in `packages/shared/` (`@repo/shared-types`).

## Tracking Format

For each new item, append a line using:

- Date: YYYY-MM-DD
- Area: folder or subsystem
- Technology: tool/framework/service
- Status: existing | introduced | deprecated
- Notes: short reason or impact

Example:

- 2026-08-29 | services/api | FastAPI | introduced | Central API for patient and operations endpoints.

## Entries

- 2026-09-11 | uis/website | HTML5 semantic markup | introduced | Structure for the bilingual public landing page and patient application form.
- 2026-09-11 | uis/website | Tailwind CSS (CDN) | introduced | Utility-first mobile-first styling with tablet and desktop breakpoints.
- 2026-09-11 | uis/website | Schema.org JSON-LD | introduced | MedicalOrganization and per-clinic MedicalClinic structured data for search visibility.
- 2026-09-11 | uis/website/js | Vanilla JavaScript | introduced | Language switching and real-time client-side form validation without a build step.
- 2026-09-11 | infra | Python http.server | introduced | Lightweight static host on port 8080 for Codespaces preview and external audit.
- 2026-09-16 | packages/shared | TypeScript domain model and utility layer | introduced | Exact HealthCore Milestone Two entities, collection operations, operational reports, and business validations.
- 2026-12-02 | infra/containerization | Docker Engine and Docker Compose v2 | existing | Containerization project source defines Docker Compose as the local orchestration layer; daemon availability verified in the development workspace.
- 2026-12-02 | services/api and uis | Docker container images | introduced | UI and FastAPI development containers use bind mounts and isolated dependency volumes for hot reload.
- 2026-12-02 | docker-compose.yml | Docker named network and volumes | introduced | Local UI/API orchestration uses healthcore-network and persists only container dependency environments.
- 2026-12-03 | services/api | SQLModel/PostgreSQL JSONB telemetry storage | introduced | Append-only telemetry table uses a reviewed Alembic revision, indexed tags, and one bulk insert per accepted batch.
- 2026-12-04 | sales forecasting | scikit-learn, pandas, matplotlib, statsmodels, uv | introduced | Reproducible monthly revenue forecasting experiment and time-series diagnostics.
- 2026-12-04 | data/pipelines/rag.py and services/api | Qdrant Client and OpenAI-compatible SDK | introduced | HealthCore policy RAG uses separate configured embedding and generation models, local Qdrant, and authenticated FastAPI access.
- 2026-12-04 | agents/support-agent and services/api | LangGraph and LangGraph MemorySaver | introduced | Explicit support-agent state graph reuses RAG retrieval and generation separately with conditional routing, checkpointing, and queryable traces.
- 2026-12-05 | mcps/company-tools and services/api | MCP Python SDK, MCP Auth, and langchain-mcp-adapters | introduced | Streamable HTTP company-tools MCP server uses OIDC bearer validation and least-privilege scopes; LangGraph consumes read-only incident status through the MCP client.
- 2026-12-07 | mcps/company-tools | HTTPX | introduced | MCP tools call HealthCore API endpoints with bounded timeouts and a separate backend bearer credential.
- 2026-12-07 | services/api/agent_memory.py | SQLite via Python sqlite3 | introduced | Separate user-scoped key/value store for approved operational memory; not connected to company Qdrant knowledge collections.
