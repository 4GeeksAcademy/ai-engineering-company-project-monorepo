# Progress — HealthCore Digital

> **Last updated:** 2026-12-06

> **This update:** Added explicit Milestone 5 (Skipped) placeholder to clarify numbering gap between Milestones 4 and 6.
> This is a living log of what has been implemented, what is in flight, and sensible next steps.

---

## ✅ Completed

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

## ⏭️ Skipped

### Milestone 5 — Telemetry

This milestone was not implemented in this project track. The numbering jumps from Milestone 4 (Agent Infrastructure) to Milestone 6 (Incident File Analyzer). No deliverables exist for Milestone 5.

---

## ✅ Completed

### Milestone 6 — HealthCore Incident File Analyzer (Incident API + Frontend)

- [x] **Incident Analysis API** (`services/incident-api/`) — FastAPI service for CSV upload, row-by-row validation, summary stats, satisfaction scoring, CSV download
- [x] **Backoffice UI** (`uis/backoffice/`) — Next.js-based internal dashboard for incident analytics, file upload, results visualization
- [x] **Shared types** (`packages/shared/types/index.ts`) — `BaseEntity`, `Id` type for cross-project use
- [x] **TypeScript compilation** — Clean pass (`tsc --noEmit` exit 0)
- [x] **Full-stack verification** — Incident API (port 8001) responding, CSV analysis workflow validated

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
- [x] **TinyDB persistence and configuration** — JSON file storage survives restarts, supports `SUPPLIER_DB_PATH`, and can be disabled for seeding with `SEED_ON_STARTUP=false`.
- [x] **Dashboard management controls** — Create suppliers, filter by category, edit monthly rates, and activate/suspend records; supports an optional API base URL for cross-origin hosting.
- [x] **Test isolation and validation hardening** — Tests use temporary TinyDB storage without changing the developer database; impossible dates, empty categories, and blank update names are rejected.
- [x] **Authentication bootstrap hardening** — API startup requires a JWT secret of at least 32 characters; bootstrap credentials must be complete and valid, and bootstrap does not change an existing account or elevate an existing USER.
- [x] **Verification** — Supplier API test suite passes (51 tests); dashboard JavaScript parses; monorepo tests pass (31 tests) and root TypeScript typecheck passes. Existing supplier database checksum is unchanged.
- [x] **Backoffice integration and end-to-end smoke coverage** — Backoffice navigation now exposes the supplier dashboard, Next.js proxies Incident and Supplier API routes via configurable targets, and `scripts/e2e-smoke.mjs` exercises dashboard access, incident sample, and supplier list/create/update/suspend/activate.
- [x] **PR #5 merged** — Squashed and merged into `main`, branch deleted.

---

### Milestone 6b — Incident API Hardening & Improvements

- [x] **33 Incident API tests** (`services/incident-api/tests/test_incidents.py`) — covers health check, file validation (empty, no file, non-CSV), valid CSV, invalid records, satisfaction scoring, export before/during/after analysis, plus 18 unit test cases for `ValidateRecord`, 4 for `ComputeMetrics`/`percent_str`/`LoadRecords`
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

### Public Website — Browser Smoke Coverage

- [x] **Playwright setup** — Added `@playwright/test`, a `test:browser` npm script, and a config that starts a local static server automatically.
- [x] **Browser scenarios** — Added five smoke tests for homepage content and enquiry link, English/Spanish language switching, mobile overflow, enquiry validation and translation, conditional fields, and successful submission.
- [x] **Documentation and ignores** — Documented browser-test setup in `README.md`; ignored Playwright reports and test artifacts.
- [x] **Validation** — Existing monorepo tests pass (31 tests), root TypeScript typecheck and production build pass, and Playwright discovers all five scenarios. Browser assertions could not be run in the Alpine workspace because Chromium's required system libraries are unavailable and cannot be installed without elevated permissions.
- [x] **Published** — Feature commit `8881a4d` merged to `main` in `17be236`, pushed to `origin/main`; working tree is clean.

---

## 🔜 Next Steps

- [ ] **Milestone 7 — RAG & Memory**: Semantic knowledge base and search over clinical/operational docs.
- [ ] **Milestone 8 — Agents**: Support, onboarding, and training agents for HealthCore staff.
- [ ] **Milestone 9 — Supplier Directory API** ✅ *Completed* (see above)
- [ ] **Milestone 10 — Workflows**: Clinic operations automations and cross-system orchestration.
- [ ] **Milestone 11 — Real-time**: Live dashboards, alerts, streaming for clinic monitoring.

---

## Known Decisions Log

| Date       | Decision                                                                                 | Rationale                                                                                                                                                                                                                                |
| ---------- | ---------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-11-23 | Created `feature/agent-memory-bank` branch for Milestone 4                               | Milestone 4 builds governance artifacts; no app scaffolding needed                                                                                                                                                                       |
| 2026-11-23 | Memory bank reflects HealthCore Digital (HealthCore outpatient healthcare)               | Assigned company from CONTEXT.md                                                                                                                                                                                                         |
| 2026-11-23 | `.agents/rules/` uses `healthcore-conventions.md` as the first rule                      | Covers naming, import paths, status/stage label requirement — concrete and actionable                                                                                                                                                    |
| 2026-11-23 | Skill: `memory-bank-update` created                                                      | Common recurring task; criteria are fully verifiable without subjective judgment                                                                                                                                                         |
| 2026-11-23 | Created `BRIEFING.md` at repo root from HealthCore general context                       | Canonical company briefing from syllabus `00-general-contexts/` — identity, departments, problems, and why choose HealthCore                                                                                                             |
| 2026-11-23 | Repurposed `CONTEXT.md` for Milestone 4 (agent governance focus)                         | Moved Milestone 1 website specs to `CONTEXT-healthcore-milestone1.md`; CONTEXT.md now scoped to agent infrastructure, stack, and folder map                                                                                              |
| 2026-11-27 | Created `healthcore-BRIEFING.en.md` at repo root from pasted HealthCore briefing content | Full HealthCore company briefing with all departments, challenges, leadership, and "Why Choose HealthCore" — replaces dependency on generic template placeholder; memory bank updated to reference it as canonical source                |
| 2026-12-02 | Added root pytest configuration and committed dashboard screenshot assets                | `pytest.ini` makes shared `packages` imports reliable when tests run from the monorepo root. Screenshot assets document the Incident File Analyzer dashboard under `screenshots/company_screenshots/`.                                   |
| 2026-12-02 | Implemented `services/supplier-directory-api/` — Supplier Directory API                  | Lightweight FastAPI service for centralised supplier registry. 7 endpoints, 15 seed suppliers, 46 tests. Business rules: currency/country validation, rate audit trail, suspension over deletion. PR #5 squashed and merged into `main`. |
| 2026-12-03 | Integrated backoffice routes for Incident and Supplier APIs                              | Unified navigation and configurable Next.js proxies let the backoffice reach both independent services; added a repeatable smoke flow in `scripts/e2e-smoke.mjs`.                                                                        |
| 2026-12-04 | Added and merged public website Playwright browser smoke tests                           | Five browser scenarios cover homepage content, localization, mobile layout, and enquiry-form workflows. Unit tests, typecheck, build, and test discovery passed; browser execution remains to be verified in an environment with compatible Chromium dependencies. |
| 2026-12-04 | Reconciled planned milestone numbering                                                  | Supplier Directory API is completed Milestone 9; planned Workflows and Real-Time are now Milestones 10 and 11, respectively. RAG (7) and Agents (8) keep their existing numbers.                                                               |
| 2026-12-06 | Added explicit Milestone 5 (Skipped) placeholder                                         | Milestone 5 (Telemetry / Backend) was not implemented in this project track. Added placeholder in progress.md and plan.md to clarify the numbering gap between Milestones 4 and 6.                                                           |
