# HealthCore Digital — Full Project Plan

> **Created:** 2026-12-02
> **Source:** Compiled from `CONTEXT.md`, `healthcore-BRIEFING.en.md`, `AGENTS.md`, `memory-bank/*`, and codebase exploration.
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
│
├── ⚙️ Backend services (services/)
│   ├── api/                     # FastAPI — Incident File Analyzer API (Milestone 6)
│   │   ├── src/app.py           # App factory, CORS, error handlers
│   │   ├── src/common/settings.py  # Env-based config (HC_INCIDENT_* prefix)
│   │   ├── src/incidents/router.py  # POST /analyze, GET /export, GET /sample
│   │   ├── src/incidents/schemas.py # Pydantic API response models
│   │   └── tests/test_incidents.py  # 33 tests (API + unit)
│   │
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

## 3. What Has Been Built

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

### Milestone 4 — AI-Driven Engineering (Agent Infrastructure)

- **`healthcore-BRIEFING.en.md`** — Full company briefing from syllabus
- **`memory-bank/`** — `projectbrief.md`, `techContext.md`, `progress.md`
- **`AGENTS.md`** — Session-start protocol, pre-commit workflow (4 steps), protected areas
- **`.agents/rules/healthcore-conventions.md`** — Status/stage labels, import paths, code placement
- **`.agents/skills/memory-bank-update/SKILL.md`** — Reusable skill for updating progress log
- **`CONTEXT.md`** repurposed for Milestone 4; Milestone 1 content → `CONTEXT-healthcore-milestone1.md`

### Milestone 5 — Telemetry *(Skipped)*

This milestone was not implemented in this project track. The numbering continues from Milestone 4 (Agent Infrastructure) to Milestone 6 (Incident File Analyzer) with no deliverables for Milestone 5.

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

### Milestone 9 — Supplier Directory API

- FastAPI supplier directory with CRUD, filtering, activation, suspension, and TinyDB persistence.
- Supplier dashboard and backoffice integration, including configurable API proxies.
- Authentication/bootstrap hardening and isolated service tests (51 supplier API tests recorded passing).
- Repeatable end-to-end smoke coverage for supplier and incident workflows.

> **Numbering note:** The roadmap order is RAG & Memory (7), Agents (8), Supplier Directory API (9, completed), Workflows (10), and Real-Time (11). Workflows is a separate milestone from the completed Supplier API.

---

## 4. Architectural Decisions

### Frontend Architecture

- **Next.js App Router** for all frontend apps under `uis/`
- API calls should use app-level request utilities where defined.

### Key Conventions

| Convention           | Rule                                                                                                                                                                             |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Branch naming**    | `feature/<milestone-name>`                                                                                                                                                       |
| **Commit messages**  | Conventional commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`)                                                                                                           |
| **Protected areas**  | `.gitignore`, `.vscode/tasks.json`, app `package.json`/`next.config.js`, `packages/shared-types/index.ts`, `healthcore-BRIEFING.en.md`, `CONTEXT.md`, `node_modules` + lockfiles |
| **Pre-commit order** | (1) Formatter → (2) Type-check/lint → (3) Update `progress.md` → (4) Self-review diff scope                                                                                      |
| **PHI compliance**   | Patient IDs never printed, logged, or exported                                                                                                                                   |
| **Code placement**   | Frontend → `uis/`, Backend → `services/`, Shared types → `packages/shared-types/`                                                                                                |

---

## 5. Technology Stack

| Layer             | Technology                           | Location                                      |
| ----------------- | ------------------------------------ | --------------------------------------------- |
| Frontend          | Next.js (App Router)                 | `uis/backoffice/`                             |
| Styling           | CSS Modules / Tailwind               | App-level `globals.css`                       |
| Backend           | FastAPI (Python)                     | `services/`                                   |
| Language          | TypeScript (strict)                  | Root `tsconfig.json`, per-app `tsconfig.json` |
| Shared Python     | Pydantic models, validation, metrics | `packages/shared/`                            |
| Shared TypeScript | `BaseEntity`, `Id`                   | `packages/shared-types/index.ts`              |
| Testing           | pytest + FastAPI TestClient          | `services/*/tests/`                           |
| Monorepo          | pnpm workspaces (partial)            | `pnpm-workspace.yaml`                         |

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

### Milestone 10 — Workflows

_n8n automations for clinic operations._

- Clinic operations workflows (appointment reminders, no-show follow-up)
- Cross-system orchestration between services
- Flows live in `workflows/`

### Milestone 11 — Real-Time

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

# Start Incident Analysis API (port 8001)
cd services/api
uvicorn src.app:app --reload --port 8001

# Start Backoffice UI (port 3000)
cd uis/backoffice
npm run dev

```

### Running Python Tests

```bash
# All tests from repo root
pytest

# Specific service tests
pytest services/api/tests/
```

---

## 8. Key Data Models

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

---

## 10. Environment Configuration

### Incident Analysis API (prefix: `HC_INCIDENT_`)

| Variable                   | Default                        | Description          |
| -------------------------- | ------------------------------ | -------------------- |
| `HC_INCIDENT_APP_NAME`     | "HealthCore Incident Analyzer" | API name             |
| `HC_INCIDENT_APP_VERSION`  | "1.0.0"                        | API version          |
| `HC_INCIDENT_CORS_ORIGINS` | `["*"]`                        | CORS allowed origins |
| `HC_INCIDENT_HOST`         | "0.0.0.0"                      | Bind address         |
| `HC_INCIDENT_PORT`         | 8001                           | Port                 |
| `HC_INCIDENT_LOG_LEVEL`    | "info"                         | Logging level        |
