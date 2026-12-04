# HealthCore — Supplier Directory API

A lightweight FastAPI service for managing HealthCore's clinical and technology suppliers across the US and UK.

## Purpose

Centralised registry of external suppliers, requested jointly by **Diane Foster** (VP of People) and **Claire Whitfield** (Chief Compliance Officer). Until now, each department managed its own list in separate spreadsheets. This API provides a single source of truth with compliance-agreement tracking (BAA/DPA), rate management, and supplier lifecycle control.

## Quick Start

```bash
# Install dependencies
uv sync

# Seed the local in-memory directory (prints inserted suppliers)
uv run seed

# Run the API (port 8002)
uvicorn src.app:app --reload --port 8002

# Open API docs
open http://localhost:8002/docs
```

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Supplier directory web interface |
| `GET` | `/health` | Health check |
| `GET` | `/suppliers` | List suppliers (filters: `?country=`, `?category=`, `?status=`) |
| `POST` | `/suppliers` | Register a new supplier |
| `GET` | `/suppliers/{id}` | Get supplier detail |
| `PATCH` | `/suppliers/{id}` | Update supplier fields |
| `POST` | `/suppliers/{id}/activate` | Activate a supplier |
| `POST` | `/suppliers/{id}/suspend` | Suspend a supplier |
| `POST` | `/auth/login` | Exchange email/password for a bearer token |
| `POST` | `/users` | Register with `X-Registration-Secret` (always creates a USER) |
| `GET` | `/auth/me` | Return the authenticated identity and profile |
| `GET` | `/auth/validate` | Internal token validation for trusted services |

Supplier listing/detail routes require a bearer token; supplier mutations require
an ADMIN token. Registration fails closed (503) until `REGISTRATION_SECRET` is
configured, and returns 403 for an absent or incorrect invitation secret.
Configure a random `JWT_SECRET_KEY` of at least 32 characters. Optional initial
admin creation requires both `BOOTSTRAP_ADMIN_EMAIL` and
`BOOTSTRAP_ADMIN_PASSWORD`.

## Business Rules

- **Currency by country:** USA → USD, UK → GBP. Inconsistent combinations are rejected.
- **Rate traceability:** Every `monthly_rate` update records a new `updated_at` timestamp for audit trail (Claire's compliance requirement).
- **Suspension, not deletion:** Suppliers are never hard-deleted — only suspended. This preserves audit history.
- **Auto-seeding:** The first `GET /suppliers` loads 15 initial suppliers (Diane and Claire's combined directory state). `uv run seed` also seeds and lists them in a fresh local process.

## Seed Data

15 suppliers pre-loaded on startup:
- 9 US suppliers (McKesson, Quest Diagnostics, Epic Systems, Availity, Twilio, AWS Healthcare, Workday, ServiceMaster Clean, Healthstream LMS)
- 6 UK suppliers (NHS Supply Chain, Synnovis UK, EMIS Health, Microsoft Azure UK, Sage Payroll UK, Nuffield Health Supplies)

## Valid Categories

`medical_supplies`, `laboratory_services`, `pharmaceutical`, `clinical_software`, `it_infrastructure`, `hr_and_payroll_software`, `cleaning_and_facilities`, `patient_communication`, `billing_and_coding_software`, `training_platforms`

## Tests

```bash
pytest tests/ -v
```

All 46 tests pass, covering:
- Health check & metadata
- CRUD operations (create, list, get, update)
- Business rule validation (currency/country, categories, statuses)
- Activate/suspend lifecycle
- Seed data validation (15 suppliers, all valid)
- Edge cases (empty fields, invalid dates, compliance values)

## Environment

See `.env.example` for all available configuration variables. Copy to `.env` and adjust as needed.
The Incident API must use the same `IDENTITY_SERVICE_TOKEN` as
`HC_INCIDENT_IDENTITY_SERVICE_TOKEN`; never commit actual `.env` values.