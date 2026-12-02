# Milestone 6 — Company Incident File Analysis

> **Status:** Planned
> **Branch:** `Company-Incident-File-Analyzer_milestone_6`
> **Created:** 2026-12-02
> **Company:** HealthCore

---

## Overview

Build a **Company Incident File Analyzer** with two phases:

1. **CLI** (`scripts/analyze.py`) — Validates a CSV of incident records against HealthCore business rules, computes metrics, and optionally exports results.
2. **Platform** — A FastAPI backend (`services/api/`) exposing the same logic via REST, plus a backoffice upload UI (`uis/backoffice/`) where staff can upload, review, and download incident analysis.

Both phases **share a single validation/metrics module** (`packages/shared/`).

---

## Reference Solution Layout

```
scripts/
  analyze.py                          # Phase 1 — CLI entry point
  incidents-healthcore.csv            # Official sample CSV (to be obtained)
packages/
  shared/
    __init__.py
    validator.py                      # CSV validation rules
    metrics.py                        # Aggregation / metrics logic
    models.py                         # Pydantic models for incident records
services/
  api/
    requirements.txt                  # FastAPI + deps
    src/
      __init__.py
      app.py                          # FastAPI application
      incidents/
        __init__.py
        router.py                     # POST /api/incidents/analyze + GET /api/incidents/results/export
      common/
        __init__.py
        settings.py                   # Environment config
  talent-pipeline-api/                # Existing — unchanged
uis/
  backoffice/                         # New Next.js app
    app/
      page.tsx                        # Upload page (drag-drop / file picker)
      results.tsx                     # Summary display
      layout.tsx
    ...
  talent-pipeline-tracker/            # Existing — unchanged
```

---

## Phase 1 — CLI (`scripts/analyze.py`)

### Command

```bash
python scripts/analyze.py scripts/incidents-healthcore.csv
```

### Functional Decomposition

| Responsibility | Implementation                                                                             |
| -------------- | ------------------------------------------------------------------------------------------ |
| Parse args     | `argparse` — accept CSV path, optional `--export` flag                                     |
| Load CSV       | `csv.DictReader` — read into list of dicts                                                 |
| Validate       | Import from `packages.shared.validator` — check each row against HealthCore business rules |
| Aggregate      | Import from `packages.shared.metrics` — compute stats on valid records                     |
| Print          | Tabulate output to console: totals, breakdowns, satisfaction                               |
| Export         | Prompt `Export results to CSV? [y / n]` → write `results.csv`                              |

### Validation Rules (from BRIEFING)

Based on the reference solution spec and HealthCore context, the CSV is expected to contain incident records with at minimum:

| Field           | Rule                                                                                                 |
| --------------- | ---------------------------------------------------------------------------------------------------- |
| `incident_id`   | Required, non-empty                                                                                  |
| `category`      | Must be within allowed set (e.g. Clinical, Operational, Billing, Compliance, IT, Patient Experience) |
| `status`        | Must be within allowed set (e.g. Open, In Progress, Closed)                                          |
| `description`   | Required, minimum length (e.g. 10 characters)                                                        |
| `date_reported` | Required, valid date                                                                                 |
| `score`         | If status=Closed, must be present and within 1-10 range (satisfaction score)                         |
| `resolved_date` | Optional                                                                                             |

**Invalid records** are:

- Counted and classified by reason
- Excluded from valid-only metrics
- Reported to the user (never silent)

### Metrics (valid records only)

1. **Total processed** — Total rows in CSV
2. **Valid records** — Passed all validation
3. **Invalid records** — Failed validation (with breakdown by reason)
4. **Breakdown by category** — Count per category
5. **Breakdown by status** — Count per status
6. **Satisfaction for closed+scored** — Count, average score (optional distribution)

### Export Prompt

```
Export results to CSV? [y / n]
```

- `y` → writes `results.csv` with columns: `metric`, `value`, optional `percentage`
- `n` → no file

---

## Phase 2 — Platform

### Shared Module (`packages/shared/`)

The same validation and metrics logic used by the CLI is extracted into `packages/shared/` and imported by both the CLI and the API.

```
packages/shared/
  __init__.py
  models.py         # Pydantic models: IncidentRecord, AnalysisResult, etc.
  validator.py      # Validate single record → list of error messages
  metrics.py        # aggregate_metrics(valid_records) → MetricsResult
```

### Backend (`services/api/`)

A new FastAPI service (separate from `talent-pipeline-api/`).

| Method | Path                            | Input                          | Output                             |
| ------ | ------------------------------- | ------------------------------ | ---------------------------------- |
| `POST` | `/api/incidents/analyze`        | `multipart/form-data` CSV file | JSON summary (same metrics as CLI) |
| `GET`  | `/api/incidents/results/export` | —                              | Downloads last analysis as CSV     |

**Error handling:**

- Empty file → `400 Bad Request`
- Not a CSV → `400 Bad Request`
- CSV with all invalid records → Still returns 200 with `valid: 0` and full invalid breakdown
- Internal errors → Appropriate HTTP status, not a 500 traceback

**CORS** configured to allow the backoffice origin.

### Frontend (`uis/backoffice/`)

A Next.js app with:

1. **Navigation menu entry** — "Incident Analysis" in the backoffice sidebar/nav
2. **Upload page** — Drag-and-drop or file picker for CSV → sends `POST /api/incidents/analyze`
3. **Summary display** — Cards/table showing:
   - General metrics (total, valid, invalid)
   - Category breakdown (table/bars)
   - Status breakdown (table/bars)
   - Satisfaction section (count, average)
   - Invalid records warning (count by type)
4. **Download button** → `GET /api/incidents/results/export`

**Design:** Light and dark mode support (CSS variables or `prefers-color-scheme`).

---

## Data File

The official sample CSV (`incidents-healthcore.csv`) must match the BRIEFING expected counts exactly.

**Need to obtain:** The CSV file from the 4Geeks syllabus content at `content/contexts/incidents-file-analysis/`. The file is expected to be named `incidents-healthcore.csv` for this HealthCore version.

---

## Implementation Order

### Step 1 — Shared validation module

1. Create `packages/shared/` Python package with `__init__.py`
2. Implement `models.py` — Pydantic models for incident record and analysis results
3. Implement `validator.py` — Per-row validation against HealthCore rules
4. Implement `metrics.py` — Aggregation logic on valid records
5. Test with a hand-crafted CSV

### Step 2 — CLI (`scripts/analyze.py`)

1. Create `scripts/analyze.py`
2. Parse CLI args
3. Load CSV, call shared validation + metrics
4. Print formatted output
5. Implement export prompt
6. Test end-to-end with the official CSV

### Step 3 — Backend (`services/api/`)

1. Scaffold FastAPI app with settings
2. Create `incidents/router.py` with analyze endpoint
3. Implement file upload → parse CSV → run shared logic → return JSON
4. Implement export endpoint (store last result in memory)
5. Add CORS, error handlers
6. Test with `curl` / `httpx`

### Step 4 — Frontend (`uis/backoffice/`)

1. Scaffold Next.js app
2. Create upload page with drag-drop
3. Display metrics results
4. Download button
5. Light/dark mode styling
6. Test end-to-end with the backend running

---

## Reviewer Checklist

### CLI

- [ ] `python scripts/analyze.py scripts/incidents-healthcore.csv` works without code edits
- [ ] Invalid records classified and shown with reasons
- [ ] Five required metric sections present (totals, category, status, satisfaction)
- [ ] Official CSV matches BRIEFING expected counts exactly
- [ ] Export prompt `y/n` works

### Backend

- [ ] `POST /api/incidents/analyze` returns same summary as CLI
- [ ] `GET /api/incidents/results/export` downloads CSV
- [ ] Input errors → appropriate HTTP status (not 500 traceback)
- [ ] Empty/bad format files handled gracefully

### Frontend

- [ ] Upload UI works without terminal
- [ ] Invalid counts visible in UI with type breakdown
- [ ] Summary shows all metric sections
- [ ] Download button works
- [ ] Light and dark mode (if backoffice has design system)

### Cross-cutting

- [ ] One shared module — not two divergent implementations
- [ ] Layout exactly as specified: `scripts/` + `packages/shared/` + `services/api/` + `uis/backoffice/`

---

## Dependencies

### Python

- `fastapi`, `uvicorn`, `python-multipart` — API server
- `pydantic` — Data validation (already in monorepo)
- `httpx` — Testing (already in monorepo)

### Node.js (Frontend)

- Next.js (App Router), TypeScript, TailwindCSS

---

## Open Questions

1. **CSV file** — Need the actual `incidents-healthcore.csv` from the 4Geeks syllabus. The column names and allowed category/status values depend on it.
2. **Backoffice UI** — Should this be a standalone Next.js app under `uis/backoffice/` or integrated into the existing `uis/talent-pipeline-tracker/`? Spec says `uis/backoffice/`.
3. **Design system** — Does the backoffice need a shared component library, or is standalone CSS sufficient?

---

## Appendix: HealthCore Incident Categories (Assumed)

Based on the HealthCore BRIEFING, plausible incident categories for the CSV:

| Category             | Example                                  |
| -------------------- | ---------------------------------------- |
| `Clinical`           | Documentation errors, treatment delays   |
| `Operational`        | Scheduling issues, supply shortages      |
| `Billing`            | Claims denials, coding errors            |
| `Compliance`         | HIPAA/GDPR concerns, audit findings      |
| `IT`                 | System outages, EHR integration failures |
| `Patient Experience` | No-show, satisfaction complaints         |

_Actual categories depend on the official CSV file._
