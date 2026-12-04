# HealthCore Digital — Full Project Plan

> **Created:** 2026-12-02
> **Source:** Compiled from `CONTEXT.md`, `healthcore-BRIEFING.en.md`, `AGENTS.md`, `memory-bank/*`, `services/architecture.md`, and codebase exploration.
> **Purpose:** Single source of truth for what has been built, how the monorepo is structured, and what comes next.

---

## 1. Company Overview

**HealthCore** is an outpatient healthcare services company founded in 2011 in Austin, Texas. It operates **12 clinics** — 9 in the US (Texas, Florida, Georgia) and 3 in the UK (London, Manchester) — offering primary care, specialist consultations, chronic disease management, and preventive health programmes. ~200 employees, ~$28M annual revenue.

**HealthCore Digital** is the internal technology unit created by CEO Dr. Sandra Okonkwo and led by CTO James Osei (6-person Austin team). The mandate: build the systems, workflows, and intelligent tools to modernise the company's operations.

### Key Leadership

| Role                         | Name                | Area                          |
| ---------------------------- | ------------------- | ----------------------------- |
| CEO & Founder                | Dr. Sandra Okonkwo  | Executive Leadership          |
| CTO                          | James Osei          | Technology                    |
| Clinical Operations Director | Dr. Marcus Reid     | ~120 clinical staff           |
| Patient Experience Manager   | Priya Nair (London) | Booking, reminders, follow-up |
| Revenue Cycle Manager        | Tom Callahan        | US & UK billing, claims       |
| Compliance & Data Governance | Claire Whitfield    | HIPAA + UK GDPR               |
| People & Workforce           | Diane Foster        | 200 employees, hiring, CME    |

### Core Challenges

| Challenge                                 | Impact                                    |
| ----------------------------------------- | ----------------------------------------- |
| Two incompatible EHR systems (US/UK)      | No unified patient records across borders |
| 22% no-show rate                          | ~$1.8M annual lost revenue                |
| 14% claims denial rate (vs 5–8% industry) | Millions in lost billing revenue          |
| Manual scheduling (phone US, diary UK)    | No shared online booking                  |
| 35 min/day clinician documentation burden | AI-addressable overhead                   |
| 47-day avg time-to-hire (clinical roles)  | 20 days above industry benchmark          |
| No unified executive dashboard            | Decisions based on stale reports          |

---

## 2. Monorepo Structure

```
ai-engineering-company-project-monorepo/
│
├── 📄 Root files
│   ├── CONTEXT.md              # Milestone 4 context (agent governance, stack, folder map)
│   ├── CONTEXT-healthcore-milestone1.md  # Archived Milestone 1 specs
│   ├── healthcore-BRIEFING.en.md         # Canonical company briefing (single source of truth)
│   ├── AGENTS.md               # Agent protocol — session start, pre-commit, protected areas
│   ├── README.md / README.es.md          # This guide
│   ├── index.html / application.html     # Milestone 1: public website + enquiry form
│   ├── styles.css / styles.min.css       # Tailwind styles
│   ├── package.json / pnpm-lock.yaml     # Root node config (public site + TS build)
│   ├── tsconfig.json / tsconfig.test.json # TypeScript config
│   ├── pytest.ini                       # Root pytest config (pythonpath = .)
│   └── robots.txt / sitemap.xml         # Public site SEO
│
├── 🧠 Agent infrastructure
│   ├── .agents/rules/            # Scoped agent conventions
│   │   └── healthcore-conventions.md    # Status/stage labels, import paths, code placement
│   └── .agents/skills/           # Reusable agent skills
│       └── memory-bank-update/SKILL.md  # Skill for updating progress.md
│
├── 📝 Memory bank (persistent project memory)
│   ├── projectbrief.md          # Business goals, KPIs, data model (status/stage values)
│   ├── techContext.md           # Stack, architecture decisions, folder conventions
│   ├── progress.md              # Living status log of all milestones
│   └── plan.md                  # THIS FILE — full project plan
│
├── 🖥️ User interfaces (uis/)
│   ├── backoffice/              # Next.js — Incident File Analyzer dashboard (Milestone 6)
│   │   ├── app/layout.tsx       # Root layout (HC header/footer, light/dark mode)
│   │   ├── app/page.tsx         # Upload & analysis display (drag-drop CSV, results)
│   │   └── app/globals.css      # CSS variables for theming
│   └── talent-pipeline-tracker/ # Next.js — Candidate Management UI (Milestone 3)
│       (installed deps only, app pages exist)
│
├── ⚙️ Backend services (services/)
│   ├── architecture.md          # Full architecture proposal (Layered FastAPI)
│   ├── api/                     # FastAPI — Incident File Analyzer API (Milestone 6)
│   │   ├── src/app.py           # App factory, CORS, error handlers
│   │   ├── src/common/settings.py  # Env-based config (HC_INCIDENT_* prefix)
│   │   ├── src/incidents/router.py  # POST /analyze, GET /export, GET /sample
│   │   ├── src/incidents/schemas.py # Pydantic API response models
│   │   └── tests/test_incidents.py  # 33 tests (API + unit)
│   │
│   └── talent-pipeline-api/     # FastAPI — Candidate Management API (Milestone 5)
│       ├── src/app.py           # App factory with all domain routers
│       ├── src/candidates/      # CRUD, search/filter, position_id support
│       ├── src/notes/           # Note lifecycle (candidate-scoped)
│       ├── src/recruitment/     # Status/stage enums, transition validation
│       ├── src/positions/       # Position CRUD with duplicate detection
│       ├── src/users/           # JWT auth (register, login, admin user mgmt)
│       ├── src/common/          # InMemoryDB, exceptions, auth, settings, SQLAlchemy models
│       ├── migrations/init.sql  # PostgreSQL schema
│       └── tests/               # conftest, test_auth, test_positions, test_users
│
├── 📦 Shared packages (packages/)
│   ├── shared/                  # Python — validation, metrics, models, loader
│   │   ├── __init__.py
│   │   ├── models.py            # Pydantic models: IncidentRecord, AnalysisMetrics, etc.
│   │   ├── validator.py         # Per-record validation (clinic, category, status, PHI-safe)
│   │   ├── metrics.py           # Aggregation: breakdowns, satisfaction scoring
│   │   └── loader.py            # CSV loading utilities
│   └── shared-types/            # TypeScript — BaseEntity, Id type
│       └── index.ts
│
├── 📜 Scripts (scripts/)
│   ├── analyze.py               # CLI incident analyzer (Milestone 6)
│   ├── briefing-healthcore.md   # Milestone 2 data-analysis briefing
│   └── incidents-healthcore.csv # Sample incident data (ignored by Copilot)
│
├── 📊 Data pipelines (data/)
│   ├── raw/                     # Untouched source data
│   ├── pipelines/               # ETL/ELT jobs
│   ├── process/                 # Clean / intermediate outputs
│   └── eval/                    # Golden sets, evaluation datasets
│
├── 🤖 Agents (agents/)
│   ├── _template/               # Agent creation template
│   └── tools/                   # Reusable agent tool connectors
│
├── 🎯 Skills (skills/)
│   ├── _template/               # Skill creation template
│   ├── code-review/             # Code review skill
│   ├── data-analysis/           # Data analysis skill (pandas cleaning, metrics)
│   │   ├── resources/common_metrics.md
│   │   └── scripts/pandas_clean.py
│   └── research/                # Research skill
│
├── 🔗 MCP servers (mcps/)
│   └── (empty — future)
│
├── 🔄 Workflows (workflows/)
│   └── (empty — future n8n flows)
│
├── 🏗️ Infrastructure (infra/)
│   └── (empty — future Docker/deploy configs)
│
├── 🏠 Internal tools (internal/)
│   └── (empty — future internal CLIs)
│
├── 📚 Documentation (docs/)
│   └── ARCHITECTURE_PROPOSAL.md  # Copy of services/architecture.md (submission path)
│
├── 📸 Screenshots (screenshots/)
│   └── company_screenshots/     # Dashboard review screenshots (Milestone 6c)
│
├── 🧪 Tests (tests/)
│   └── healthcore.test.cjs       # Root-level test file
│
└── 🏗️ TypeScript source (src/)
    ├── index.ts                  # Main entry
    ├── types/models.ts           # Claim, Appointment, Clinician interfaces
    └── utils/                    # collections, search, transformations, validations
```

---

## 3. What Has Been Built (Milestones 1–6)

### Milestone 1 — Web Fundamentals

- **Public website** (`index.html`) — Corporate landing page with clinic directory
- **Patient enquiry form** (`application.html`) — Bilingual (EN/ES) with full validation
- **CSS styling** (`styles.css` → `styles.min.css`) — Tailwind-based
- **JS i18n** (`js/`) — Internationalisation with translations
- **Structured data** — JSON-LD schema.org markup
- **Build pipeline** — `npm run build` stages site to `dist/`

### Milestone 2 — Programming Fundamentals

- **TypeScript utilities** in `src/`:
  - `types/models.ts` — Claim, Appointment, Clinician interfaces
  - `utils/collections.ts` — Collection operations
  - `utils/search.ts` — Search/filter logic
  - `utils/transformations.ts` — Data transformations
  - `utils/validations.ts` — Validation functions
- **Test suite** — `tests/healthcore.test.cjs`

### Milestone 3 — Talent Pipeline Tracker (UI)

- Candidate list view (name, position, status, stage)
- Filter by status and stage; search by name/email (client-side)
- Candidate detail view at `[id]` route
- Status and stage update from detail view
- Add and remove internal notes per candidate
- Registration form for new candidates
- Human-readable labels (raw API values never shown)
- Mock API integration

### Milestone 4 — AI-Driven Engineering (Agent Infrastructure)

- **`healthcore-BRIEFING.en.md`** — Full company briefing from syllabus
- **`memory-bank/`** — `projectbrief.md`, `techContext.md`, `progress.md`
- **`AGENTS.md`** — Session-start protocol, pre-commit workflow (4 steps), protected areas
- **`.agents/rules/healthcore-conventions.md`** — Status/stage labels, import paths, code placement
- **`.agents/skills/memory-bank-update/SKILL.md`** — Reusable skill for updating progress log
- **`CONTEXT.md`** repurposed for Milestone 4; Milestone 1 content → `CONTEXT-healthcore-milestone1.md`

### Milestone 5 — Backend (Talent Pipeline API)

- **Layered FastAPI** (`services/talent-pipeline-api/`):
  - **Recruitment domain**: `CandidateStatus`/`CandidateStage` enums, validated transitions
  - **Candidates domain**: Full CRUD, search/filter, `position_id` support
  - **Notes domain**: Candidate-scoped note lifecycle
  - **Users domain**: Registration, login, JWT auth, admin user management
  - **Positions domain**: CRUD with duplicate-title detection
  - **Cross-cutting**: Thread-safe in-memory DB, domain exceptions, global error handlers
- **Architecture document** (`services/architecture.md` + `docs/ARCHITECTURE_PROPOSAL.md`)
- **Service README** with setup, conventions, and endpoint reference

### Milestone 5b — Backend Enhancements

- **PostgreSQL persistence**: SQLAlchemy async ORM models, `migrations/init.sql`
- **JWT auth**: `python-jose` + `passlib`/`bcrypt`, `get_current_user()` / `get_optional_user()` dependencies
- **Users domain**: Register, login, `GET /auth/me`, admin `GET/DELETE /users`
- **Positions domain**: Full CRUD with auth enforcement
- **Candidates updated**: `position_id` replaces `position: str`

### Milestone 6 — Incident File Analyzer

- **Shared validation module** (`packages/shared/`):
  - `models.py` — Pydantic models for incident records, validation errors, analysis metrics
  - `validator.py` — Per-record validation (clinic, category, date, description, patient_id, score)
  - `metrics.py` — Aggregation: category/status/country breakdowns, satisfaction scoring
  - `loader.py` — CSV loading (file + text)
- **CLI** (`scripts/analyze.py`) — Full featured with formatted output and CSV export prompt
- **FastAPI backend** (`services/api/`):
  - `POST /api/incidents/analyze` — CSV upload + analysis
  - `GET /api/incidents/results/export` — Download last analysis as CSV
  - `GET /api/incidents/sample` — Analyse bundled sample CSV
  - CORS, error handling, 50MB upload limit
- **Backoffice UI** (`uis/backoffice/`):
  - Next.js App Router dashboard
  - Drag-drop / file picker CSV upload
  - Summary cards (total, valid, invalid)
  - Category, status, country breakdowns
  - Satisfaction score display
  - Light/dark mode support
  - Download results button
  - Auto-loads sample CSV on mount
- **Shared types** (`packages/shared/types/index.ts`) — `BaseEntity`, `Id`

### Milestone 6b — Hardening & Improvements

- 33 incident API tests (integration + unit)
- File upload hardening (50MB max, empty file rejection, CSV-only)
- Fixed fragile `sys.path.insert` patterns with deduplication
- CORS config normalised to `List[str]`
- Environment config system for both APIs (`.env.example`, settings)
- Cleaned up unused imports, fixed `packages/shared/package.json`

### Milestone 6c — Repository Verification

- Root `pytest.ini` with `pythonpath = .`
- Dashboard screenshots under `screenshots/company_screenshots/`
- Verified: Incident API tests pass (33), backoffice TS compiles, Next.js builds
- Merge conflict resolved, PR #4 merged into `main`

---

## 4. Architectural Decisions

### Backend Architecture: Layered FastAPI

```
API Layer (routers) → Service Layer (business logic) → Repository Layer (data access)
```

- **Why**: Reliability, auditability, and maintainability over rapid delivery
- **Domain-based organisation**: `candidates/`, `notes/`, `recruitment/`, `users/`, `positions/`
- **Two separate FastAPI services**:
  - `talent-pipeline-api` (port 8000) — Candidate management (Milestones 5, 5b)
  - `api` (port 8001) — Incident analysis (Milestone 6)

### Frontend Architecture

- **Next.js App Router** for all frontend apps under `uis/`
- **`lib/api.ts`** — All API calls go through shared client; components never call `fetch` directly
- **Human-readable labels** — Raw API enums never rendered; label maps in `projectbrief.md`
- **Client-side filtering** via `useRecordsFilters` hook

### Key Conventions

| Convention           | Rule                                                                                                                                                                             |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Branch naming**    | `feature/<milestone-name>`                                                                                                                                                       |
| **Commit messages**  | Conventional commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`)                                                                                                           |
| **Protected areas**  | `.gitignore`, `.vscode/tasks.json`, app `package.json`/`next.config.js`, `packages/shared-types/index.ts`, `healthcore-BRIEFING.en.md`, `CONTEXT.md`, `node_modules` + lockfiles |
| **Pre-commit order** | (1) Formatter → (2) Type-check/lint → (3) Update `progress.md` → (4) Self-review diff scope                                                                                      |
| **PHI compliance**   | Patient IDs never printed, logged, or exported                                                                                                                                   |
| **API abstraction**  | All fetches go through `lib/api.ts`                                                                                                                                              |
| **Notes visibility** | Notes only in candidate detail view, never in list/summary                                                                                                                       |
| **Code placement**   | Frontend → `uis/`, Backend → `services/`, Shared types → `packages/shared-types/`                                                                                                |

---

## 5. Technology Stack

| Layer                       | Technology                           | Location                                          |
| --------------------------- | ------------------------------------ | ------------------------------------------------- |
| Frontend                    | Next.js (App Router)                 | `uis/talent-pipeline-tracker/`, `uis/backoffice/` |
| Styling                     | CSS Modules / Tailwind               | App-level `globals.css`                           |
| Backend (Candidate Mgmt)    | FastAPI (Python)                     | `services/talent-pipeline-api/`                   |
| Backend (Incident Analysis) | FastAPI (Python)                     | `services/api/`                                   |
| Language                    | TypeScript (strict)                  | Root `tsconfig.json`, per-app `tsconfig.json`     |
| Shared Python               | Pydantic models, validation, metrics | `packages/shared/`                                |
| Shared TypeScript           | `BaseEntity`, `Id`                   | `packages/shared-types/index.ts`                  |
| Auth                        | JWT (HS256) + bcrypt                 | `services/talent-pipeline-api/src/common/auth.py` |
| Database (dev)              | In-memory (thread-safe)              | `services/talent-pipeline-api/src/common/`        |
| Database (prod)             | PostgreSQL (async SQLAlchemy)        | `migrations/init.sql`                             |
| Testing                     | pytest + FastAPI TestClient          | `services/*/tests/`                               |
| Monorepo                    | pnpm workspaces (partial)            | `pnpm-workspace.yaml`                             |

---

## 6. What's Next — Upcoming Milestones

### Milestone 7 — RAG & Memory ⬅️ **NEXT**

_Semantic knowledge base and search over clinical/operational documents._

- Set up a vector database (ChromaDB, Qdrant, or pgvector)
- Build document ingestion pipeline for HealthCore documentation (compliance, clinical, operational)
- Implement RAG-based Q&A over company policies
- Semantic search over clinical/operational docs
- Possible data sources: `data/`, `docs/`, compliance documentation

### Milestone 8 — Agents

_Support, onboarding, and training agents for HealthCore staff._

- Create agents under `agents/` (starting from `_template/`)
- Employee support agent for HR/IT queries
- Onboarding agent for new clinical staff
- Training assistant for CME tracking and compliance
- Use skills from `.agents/skills/` and `skills/`

### Milestone 9 — Workflows

_n8n automations for recruitment and clinic operations._

- Recruitment pipeline automation (status transitions, notifications)
- Clinic operations workflows (appointment reminders, no-show follow-up)
- Cross-system orchestration between services
- Flows live in `workflows/`

### Milestone 10 — Real-Time

_Live dashboards, alerts, streaming for clinic monitoring._

- Real-time executive dashboard
- WebSocket-based live monitoring
- Telemetry from clinics (appointment volume, wait times, etc.)
- Threshold-based alerts and notification system

---

## 7. Running the Project

### Prerequisites

- Node.js (for Next.js frontends)
- Python 3.10+ (for FastAPI services)
- pnpm (workspace management)
- PostgreSQL (optional, for production mode)

### Quick Start

```bash
# Install root dependencies
npm install

# Build the public site
npm run build

# Run TypeScript type check
npm run typecheck

# Run tests
npm test

# Start Talent Pipeline API (port 8000)
cd services/talent-pipeline-api
uvicorn src.app:app --reload --port 8000

# Start Incident Analysis API (port 8001)
cd services/api
uvicorn src.app:app --reload --port 8001

# Start Backoffice UI (port 3000)
cd uis/backoffice
npm run dev

# Start Talent Pipeline Tracker UI
cd uis/talent-pipeline-tracker
npm run dev
```

### Running Python Tests

```bash
# All tests from repo root
pytest

# Specific service tests
pytest services/api/tests/
pytest services/talent-pipeline-api/tests/
```

---

## 8. Key Data Models

### Candidate (Talent Pipeline)

| Field         | Type       | Notes                                                                               |
| ------------- | ---------- | ----------------------------------------------------------------------------------- |
| `id`          | int (auto) | Auto-increment                                                                      |
| `name`        | str        | Full name                                                                           |
| `email`       | str        | Unique                                                                              |
| `phone`       | str        | Optional                                                                            |
| `position_id` | int (FK)   | Links to Position                                                                   |
| `status`      | enum       | `received`, `in_progress`, `selected`, `discarded`                                  |
| `stage`       | enum       | `pending`, `review`, `personal_interview`, `technical_interview`, `offer_presented` |
| `notes`       | relation   | Candidate-scoped, detail view only                                                  |

### Incident Record (File Analysis)

| Field                | Type      | Validation                                                                 |
| -------------------- | --------- | -------------------------------------------------------------------------- |
| `incident_id`        | str       | Required, non-empty                                                        |
| `date`               | str       | Format YYYY-MM-DD                                                          |
| `clinic_id`          | str       | Must be in `VALID_CLINICS` (12 codes)                                      |
| `country`            | str       | Must match clinic's country (US/UK)                                        |
| `category`           | str       | One of: APPOINTMENT, BILLING, CLINICAL_CARE, ACCESSIBILITY, ADMINISTRATIVE |
| `description`        | str       | Min 5 characters                                                           |
| `status`             | str       | OPEN, CLOSED, DISCARDED                                                    |
| `patient_id`         | str       | Format PAT-XXXXXX — **PHI, never exposed**                                 |
| `satisfaction_score` | str (opt) | Integer 1–5, required if CLOSED                                            |

---

## 9. Validation Rules Summary

### Incident Records

| Rule                           | Error Reason         |
| ------------------------------ | -------------------- |
| Invalid or missing `clinic_id` | `INVALID_CLINIC`     |
| `country` doesn't match clinic | `COUNTRY_MISMATCH`   |
| Invalid or missing `category`  | `INVALID_CATEGORY`   |
| Invalid date format            | `INVALID_DATE`       |
| Description < 5 characters     | `EMPTY_DESCRIPTION`  |
| Missing/invalid `patient_id`   | `MISSING_PATIENT_ID` |
| Closed case, no score          | `CLOSED_NO_SCORE`    |
| Score not in 1–5 range         | `SCORE_OUT_OF_RANGE` |

### Candidate Status Transitions

| From          | To                        |
| ------------- | ------------------------- |
| `received`    | `in_progress`             |
| `in_progress` | `selected` or `discarded` |
| `selected`    | (terminal)                |
| `discarded`   | (terminal)                |

---

## 10. Environment Configuration

### Talent Pipeline API (prefix: `HC_`)

| Variable          | Default                                    | Description            |
| ----------------- | ------------------------------------------ | ---------------------- |
| `HC_TITLE`        | "HealthCore — Talent Pipeline Tracker API" | API title              |
| `HC_DESCRIPTION`  | (long string)                              | API description        |
| `HC_VERSION`      | "1.0.0"                                    | API version            |
| `HC_CORS_ORIGINS` | `["*"]`                                    | CORS allowed origins   |
| `HC_DATABASE_URL` | (none)                                     | PostgreSQL URL (async) |
| `HC_LOG_LEVEL`    | "info"                                     | Logging level          |

### Incident Analysis API (prefix: `HC_INCIDENT_`)

| Variable                   | Default                        | Description          |
| -------------------------- | ------------------------------ | -------------------- |
| `HC_INCIDENT_APP_NAME`     | "HealthCore Incident Analyzer" | API name             |
| `HC_INCIDENT_APP_VERSION`  | "1.0.0"                        | API version          |
| `HC_INCIDENT_CORS_ORIGINS` | `["*"]`                        | CORS allowed origins |
| `HC_INCIDENT_HOST`         | "0.0.0.0"                      | Bind address         |
| `HC_INCIDENT_PORT`         | 8001                           | Port                 |
| `HC_INCIDENT_LOG_LEVEL`    | "info"                         | Logging level        |
