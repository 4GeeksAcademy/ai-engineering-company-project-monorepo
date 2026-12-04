# Progress — HealthCore Digital

> **Last updated:** 2026-12-02

> **This update:** Milestone 6 finalised and Milestone 9 Supplier Directory API implemented (46 tests); PRs #4 and #5 merged into `main`. `.gitignore` hardened to exclude `out/` and `.next/` build artifacts.
> This is a living log of what has been implemented, what is in flight, and sensible next steps.

---

## ✅ Completed

### Milestone 3 — Talent Pipeline Tracker (UI)

- [x] Candidate list view with name, position, status, and stage columns
- [x] Filter by status and stage; search by name/email (client-side, no reload)
- [x] Candidate detail view at `[id]` route
- [x] Status and stage update from detail view
- [x] Add and remove internal notes per candidate
- [x] Registration form for new candidates (referrals, corrections)
- [x] Human-readable labels for all status and stage values (raw API values never shown)
- [x] Mock API integration via shared backend endpoint

### Milestone 4 — AI-driven Engineering (agent infrastructure)

- [x] `BRIEFING.md` — full HealthCore company briefing from syllabus general contexts
- [x] `healthcore-BRIEFING.en.md` — canonical HealthCore company briefing (replaces old `BRIEFING.md`)
- [x] `memory-bank/projectbrief.md` — updated with full HealthCore leadership, challenges, KPIs (references `healthcore-BRIEFING.en.md`)
- [x] `memory-bank/techContext.md` — updated to reference `healthcore-BRIEFING.en.md` as canonical source
- [x] `memory-bank/progress.md` — this log
- [x] `CONTEXT.md` — repurposed for Milestone 4 (agent governance, stack, folder map); Milestone 1 content preserved in `CONTEXT-healthcore-milestone1.md`
- [x] `AGENTS.md` — session-start protocol, pre-commit workflow (≥4 steps), protected areas, references `BRIEFING.md`
- [x] `.agents/rules/` — at least one scoped, actionable rule file
- [x] `.agents/skills/` — at least one skill with objective, documented inputs, verifiable acceptance criteria
- [x] Folder mapping documented in `techContext.md` (where `/uis/website`, `/uis/backoffice`, `/services` go)

---

## ✅ Completed

### Milestone 5 — Backend (Talent Pipeline API)

- [x] `services/architecture.md` — Full architecture proposal with HealthCore-specific assumptions, layered architecture justification, domain-based organization (candidates, notes, recruitment, users), API endpoint assumptions for candidates and notes, status/stage label mappings, error handling patterns, auditability considerations, and risk mitigations.
- [x] Architecture decision: **Layered FastAPI** with API → Service → Repository layers, organized by recruiting domain rather than by technical feature or single position.
- [x] `services/talent-pipeline-api/` — **Implemented backend** following the layered architecture:

  **Recruitment domain** (`src/recruitment/`)
  - `CandidateStatus` enum: `received`, `in_progress`, `selected`, `discarded`
  - `CandidateStage` enum: `pending`, `review`, `personal_interview`, `technical_interview`, `offer_presented`
  - Human-readable label maps (single source of truth)
  - Validated status and stage transition rules (e.g. `discarded` is terminal, `pending` → `review` or `personal_interview` only)

  **Candidates domain** (`src/candidates/`)
  - API router: `GET/POST /candidates`, `GET/PUT/PATCH/DELETE /candidates/{id}`
  - Service layer: business rules, transition validation, search/filter logic
  - Repository layer: data access abstraction
  - Pydantic schemas for create, update, partial-update, and response models

  **Notes domain** (`src/notes/`)
  - API router: `GET/POST /candidates/{id}/notes`, `DELETE /notes/{noteId}`
  - Service layer: note lifecycle management
  - Repository layer: candidate-scoped note access

  **Cross-cutting** (`src/common/`)
  - Thread-safe in-memory database (`InMemoryDB`) with auto-increment IDs and timestamps
  - Domain-specific exceptions: `NotFoundError`, `StatusTransitionError`, `StageTransitionError`
  - Global exception handlers with consistent JSON error responses (no silent failures)

- [x] **Verified end-to-end**: health check, CRUD for candidates and notes, status/stage transitions with validation, search and filter, invalid transition rejection (400 with clear message), 404 handling for missing resources, concurrent-safety via threading.Lock
- [x] `docs/ARCHITECTURE_PROPOSAL.md` — Copy of `services/architecture.md` at the expected submission path.
- [x] **Initial Technical Decisions & Next Steps** section added to architecture document — covers FastAPI + Pydantic v2, layered architecture, in-memory store, domain-based modules, environment-based configuration, and concrete next steps (PostgreSQL, auth, users/positions domains, API versioning).
- [x] **Environment configuration system** — `src/common/settings.py` centralises all config via env vars (with `.env` support via `python-dotenv`); `app.py` reads `title`, `description`, `version`, and `cors_origins` from settings instead of hardcoded values; `.env.example` documents all available variables.

### Milestone 6 — HealthCore Incident File Analyzer (Incident API + Frontend)

- [x] **Incident Analysis API** (`services/api/`) — FastAPI service for CSV upload, row-by-row validation, summary stats, satisfaction scoring, CSV download
- [x] **Backoffice UI** (`uis/backoffice/`) — Next.js-based internal dashboard for incident analytics, file upload, results visualization
- [x] **Shared types** (`packages/shared/types/index.ts`) — `BaseEntity`, `Id` type for cross-project use
- [x] **TypeScript compilation** — Clean pass (`tsc --noEmit` exit 0)
- [x] **Full-stack verification** — Incident API (port 8001) responding, CSV analysis workflow validated

### Milestone 5b — Backend Enhancements

- [x] **PostgreSQL persistence layer**
  - `src/common/database.py` — Dual-mode database: existing `InMemoryDB` kept intact, added async PostgreSQL support via `get_async_engine()`, `get_async_session_factory()`, `get_async_session()`, `is_postgres_configured()`
  - `src/common/models.py` — SQLAlchemy ORM models for `UserModel`, `PositionModel`, `CandidateModel`, `NoteModel` with proper foreign keys and cascade deletes
  - `migrations/init.sql` — PostgreSQL schema with indexes and constraints
  - `requirements.txt` — Added `sqlalchemy[asyncio]`, `asyncpg`, `passlib[bcrypt]`, `python-jose[cryptography]`, `bcrypt`

- [x] **Authentication & Authorization**
  - `src/common/auth.py` — JWT token creation/decode (HS256), password hashing with bcrypt, FastAPI dependencies: `get_current_user()` (Bearer token, 401 on missing/invalid), `get_optional_user()` (returns None if no token)
  - Registration endpoint creates user + returns JWT; login verifies credentials + returns JWT
  - Write endpoints (positions, users admin) require authentication; read endpoints optionally accept it

- [x] **Users domain** (`src/users/`)
  - Schemas: `UserCreate`, `UserLogin`, `UserResponse`, `TokenResponse`
  - Repository: `UsersRepository` with `get_by_email()`, CRUD
  - Service: `register()`, `login()`, `get_user()`, `list_users()`, `delete_user()`
  - Router: `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `GET/DELETE /users` (admin)

- [x] **Positions domain** (`src/positions/`)
  - Schemas: `PositionCreate`, `PositionUpdate`, `PositionPartialUpdate`, `PositionResponse`
  - Repository: `PositionsRepository` with `get_by_title()`, CRUD
  - Service: `create_position()` with duplicate-title detection (409), `list_positions(active_only)`, unique validation on update
  - Router: `GET/POST /positions`, `GET/PUT/PATCH/DELETE /positions/{id}`

- [x] **Candidates domain updated**
  - `position_id: Optional[int]` replaces `position: str` in create/update/response schemas
  - Search/filter supports `position_id` query parameter
  - Service layer updated for `position_id` field

- [x] **Verified end-to-end**: health check, user register/login, JWT auth (401 without token), users list (admin), positions CRUD (auth enforced), candidates with `position_id`, notes CRUD

---

### Milestone 9 — Supplier Directory API

- [x] **New service** (`services/supplier-directory-api/`) — Lightweight FastAPI service for managing HealthCore's clinical and technology suppliers across the US and UK.
- [x] **7 REST endpoints** — Create, list (with `?country=`, `?category=`, `?status=` filters), get, update, activate, suspend.
- [x] **Business rules enforced**:
  - Currency must match country (USA → USD, UK → GBP) — inconsistent combinations rejected (422).
  - Rate changes automatically record `updated_at` for audit traceability (Claire's compliance requirement).
  - Suspension, not deletion — suppliers are never hard-deleted, preserving audit history.
- [x] **15 seed suppliers** — Auto-loaded on first request from Diane & Claire's combined directory state (McKesson, NHS Supply Chain, Quest Diagnostics, Synnovis UK, Epic Systems, EMIS Health, Availity, Twilio, AWS Healthcare, Microsoft Azure UK, Workday, Sage Payroll UK, ServiceMaster Clean, Healthstream LMS, Nuffield Health Supplies).
- [x] **46 comprehensive tests** — All passing (CRUD, filtering, validation, activate/suspend lifecycle, seed data integrity, edge cases).
- [x] **Environment configuration** — `.env.example` with `API_TITLE`, `CORS_ORIGINS`, `SEED_ON_STARTUP`, etc.
- [x] **Supplier directory dashboard** — The API root serves a searchable, filterable HTML listing backed by `GET /suppliers`, so opening port 8002 displays supplier records rather than API metadata.
- [x] **PR #5 merged** — Squashed and merged into `main`, branch deleted.

---

### Milestone 6b — Incident API Hardening & Improvements

- [x] **33 Incident API tests** (`services/api/tests/test_incidents.py`) — covers health check, file validation (empty, no file, non-CSV), valid CSV, invalid records, satisfaction scoring, export before/during/after analysis, plus 18 unit test cases for `ValidateRecord`, 4 for `ComputeMetrics`/`percent_str`/`LoadRecords`
- [x] **File upload hardening** — 50MB max file size limit, empty file rejection with clear error message
- [x] **Fixed fragile `sys.path.insert`** — Imports now come AFTER path setup; path deduplication (checks `sys.path` before inserting); cleaner path resolution using `parents[4]`
- [x] **CORS config normalised** — Both APIs now use `List[str]` for `cors_origins` instead of comma-separated string hack
- [x] **`log_level` setting** — Added to Incident API settings for consistent logging configuration
- [x] **`.env.example`** — Created documenting all `HC_INCIDENT_*` env vars
- [x] **Fixed `packages/shared/package.json`** — Corrected name, version, removed incorrect `main`/`types` fields pointing to non-existent TypeScript file
- [x] **Unused import cleanup** — Removed unused `SCORE_LABELS` import from incidents router

### Milestone 6c — Repository Verification and Screenshot Assets

- [x] **Monorepo pytest configuration** — Added root `pytest.ini` with `pythonpath = .` so shared `packages` imports work from the repository root.
- [x] **Dashboard screenshots** — Added three Incident File Analyzer review screenshots under `screenshots/company_screenshots/`.
- [x] **Verification** — Confirmed Incident API tests pass (33 tests), backoffice TypeScript passes, and Next.js production build completes successfully.
- [x] **Milestone 6 finalised** — Merge conflict resolved, PR #4 ([#4](https://github.com/La2ryx/ai-engineering-company-project-monorepo/pull/4)) merged into `main`. `tsconfig.json` conflict reconciled, `.gitignore` hardened (`uis/backoffice/out/`, `uis/backoffice/.next/`). Workspace clean, no errors.

---

## 🔜 Next Steps

- [ ] **Milestone 7 — RAG & Memory**: Semantic knowledge base and search over clinical/operational docs.
- [ ] **Milestone 8 — Agents**: Support, onboarding, and training agents for HealthCore staff.
- [ ] **Milestone 10 — Real-time**: Live dashboards, alerts, streaming for clinic monitoring.

---

## Known Decisions Log

| Date       | Decision                                                                                 | Rationale                                                                                                                                                                                                                                                                             |
| ---------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --- | ---------- | ------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-11-23 | Created `feature/agent-memory-bank` branch for Milestone 4                               | Milestone 4 builds governance artifacts; no app scaffolding needed                                                                                                                                                                                                                    |
| 2026-11-23 | Memory bank reflects HealthCore Digital (HealthCore outpatient healthcare)               | Assigned company from CONTEXT.md                                                                                                                                                                                                                                                      |
| 2026-11-23 | `.agents/rules/` uses `healthcore-conventions.md` as the first rule                      | Covers naming, import paths, status/stage label requirement — concrete and actionable                                                                                                                                                                                                 |
| 2026-11-23 | Skill: `memory-bank-update` created                                                      | Common recurring task; criteria are fully verifiable without subjective judgment                                                                                                                                                                                                      |
| 2026-11-23 | Created `BRIEFING.md` at repo root from HealthCore general context                       | Canonical company briefing from syllabus `00-general-contexts/` — identity, departments, problems, and why choose HealthCore                                                                                                                                                          |
| 2026-11-23 | Repurposed `CONTEXT.md` for Milestone 4 (agent governance focus)                         | Moved Milestone 1 website specs to `CONTEXT-healthcore-milestone1.md`; CONTEXT.md now scoped to agent infrastructure, stack, and folder map                                                                                                                                           |
| 2026-11-27 | Created `healthcore-BRIEFING.en.md` at repo root from pasted HealthCore briefing content | Full HealthCore company briefing with all departments, challenges, leadership, and "Why Choose HealthCore" — replaces dependency on generic template placeholder; memory bank updated to reference it as canonical source                                                             |
| 2026-11-30 | Implemented `services/talent-pipeline-api/` as layered FastAPI backend                   | Architecture proposed in `services/architecture.md` validated and implemented. In-memory store with threading.Lock prevents spreadsheet-style data corruption. Domain-based organisation (candidates, notes, recruitment, users). Status/stage transitions are validated server-side. |
| 2026-11-30 | Created `docs/ARCHITECTURE_PROPOSAL.md` at expected submission path                      | Copied from `services/architecture.md` to match the reference solution deliverable location (`docs/ARCHITECTURE_PROPOSAL.md`).                                                                                                                                                        |
| 2026-11-30 | Added "Initial Technical Decisions and Next Steps" section to architecture document      | Fills the structural gap identified in the reference checklist — documents FastAPI conventions, environment-based config, and concrete next steps for PostgreSQL, auth, and API versioning.                                                                                           |
| 2026-11-30 | Added environment configuration system (`src/common/settings.py`, `.env.example`)        | Centralises all configuration (API metadata, CORS origins, database URL, log level) via env vars with `.env` support. Replaces hardcoded values in `app.py`. Addresses the "environment drift" risk and CORS-per-environment gap from the checklist.                                  |
| 2026-12-02 | Added root pytest configuration and committed dashboard screenshot assets                | `pytest.ini` makes shared `packages` imports reliable when tests run from the monorepo root. Screenshot assets document the Incident File Analyzer dashboard under `screenshots/company_screenshots/`.                                                                                |
| 2026-12-02 | Added `out/types/**/*.ts` to tsconfig includes and hardened `.gitignore`                 | Ensures TypeScript analyses generated type stubs; `uis/backoffice/out/` and `uis/backoffice/.next/` excluded to keep git status clean. Resolved merge conflict with `main` and merged PR #4.                                                                                  |
| 2026-12-02 | Implemented `services/supplier-directory-api/` — Supplier Directory API                  | Lightweight FastAPI service for centralised supplier registry. 7 endpoints, 15 seed suppliers, 46 tests. Business rules: currency/country validation, rate audit trail, suspension over deletion. PR #5 squashed and merged into `main`.                                              |
