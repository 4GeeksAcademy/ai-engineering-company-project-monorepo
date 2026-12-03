# HealthCore — Supplier Directory API

A lightweight FastAPI service for managing HealthCore's clinical and technology suppliers across the US and UK.

## Purpose

Centralised registry of external suppliers, requested jointly by **Diane Foster** (VP of People) and **Claire Whitfield** (Chief Compliance Officer). Until now, each department managed its own list in separate spreadsheets. This API provides a single source of truth with compliance-agreement tracking (BAA/DPA), rate management, and supplier lifecycle control.

## Quick Start

```bash
# Install dependencies
uv sync

# Seed the persistent local directory (prints inserted suppliers)
uv run seed

# Run the API (port 8002)
uv run uvicorn src.app:app --reload --port 8002

# Open API docs
open http://localhost:8002/docs
```

## Backoffice integration

The Next.js backoffice serves the management dashboard at
`/supplier-directory.html` and proxies `/suppliers/*` to this API. Start the
supplier service on port 8002 and the Incident API on port 8001, then run the
backoffice from `uis/backoffice` with `npm run dev`. Override the API targets
with `SUPPLIER_API_PROXY_TARGET` and `INCIDENT_API_PROXY_TARGET` when the
services run elsewhere. The older `API_PROXY_TARGET` remains supported for the
Incident API. With both APIs and the backoffice running, execute
`node scripts/e2e-smoke.mjs` from the repository root to verify dashboard
loading and incident/supplier API flows through the backoffice proxy.

To use pip rather than uv, install with `pip install -r requirements.txt`.

Run these commands from `services/supplier-directory-api`. Supplier records are
stored in `supplier_directory.json` using TinyDB and persist across restarts.
Set `SUPPLIER_DB_PATH` to use a different file (for example, a mounted durable
volume in a deployment). The default database file is local runtime data and
should not be committed as application source or treated as production backup.

## Endpoints

| Method  | Path                       | Description                                                     |
| ------- | -------------------------- | --------------------------------------------------------------- |
| `GET`   | `/`                        | Supplier directory web interface                                |
| `GET`   | `/health`                  | Health check                                                    |
| `GET`   | `/suppliers`               | List suppliers (filters: `?country=`, `?category=`, `?status=`) |
| `POST`  | `/suppliers`               | Register a new supplier                                         |
| `GET`   | `/suppliers/{id}`          | Get supplier detail                                             |
| `PATCH` | `/suppliers/{id}`          | Update supplier fields                                          |
| `POST`  | `/suppliers/{id}/activate` | Activate a supplier                                             |
| `POST`  | `/suppliers/{id}/suspend`  | Suspend a supplier                                              |

## Business Rules

- **Currency by country:** USA → USD, UK → GBP. Inconsistent combinations are rejected.
- **Rate traceability:** Every `monthly_rate` update records a new `updated_at` timestamp for audit trail (Claire's compliance requirement).
- **Suspension, not deletion:** Suppliers are never hard-deleted — only suspended. This preserves audit history.
- **Auto-seeding:** When `SEED_ON_STARTUP=true` (the default), API requests seed the 15 initial suppliers only when the database is empty. Set it to `false` to disable automatic seeding. Existing data is never overwritten. `uv run seed` writes to the same persistent store and reports its current contents.

## Seed Data

15 suppliers in the initial seed dataset:

- 9 US suppliers (McKesson, Quest Diagnostics, Epic Systems, Availity, Twilio, AWS Healthcare, Workday, ServiceMaster Clean, Healthstream LMS)
- 6 UK suppliers (NHS Supply Chain, Synnovis UK, EMIS Health, Microsoft Azure UK, Sage Payroll UK, Nuffield Health Supplies)

## Valid Categories

`medical_supplies`, `laboratory_services`, `pharmaceutical`, `clinical_software`, `it_infrastructure`, `hr_and_payroll_software`, `cleaning_and_facilities`, `patient_communication`, `billing_and_coding_software`, `training_platforms`

## Tests

```bash
pytest tests/ -v
```

Tests cover:

- Health check & metadata
- CRUD operations (create, list, get, update)
- Business rule validation (currency/country, categories, statuses)
- Activate/suspend lifecycle
- Seed data validation (15 suppliers, all valid)
- Edge cases (empty fields, invalid dates, compliance values)

## Environment

Configuration: `SEED_ON_STARTUP` controls automatic seed loading, and
`SUPPLIER_DB_PATH` selects the TinyDB JSON file (default:
`supplier_directory.json` in the service directory). The service can be run
from this directory with `uv run uvicorn src.app:app --reload --port 8002`.
The dashboard uses the same origin by default; if hosted separately, configure
`window.SUPPLIER_API_BASE` before the page script runs or pass an `apiBase`
query parameter. The API must allow that origin through `CORS_ORIGINS`.
