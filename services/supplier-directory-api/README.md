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

The Next.js backoffice (`uis/backoffice/`) has a native React/TSX supplier
management page at `/suppliers`. The separate `/supplier-api/` prefix forwards
requests to this service: `/supplier-api/suppliers` returns JSON and
`/supplier-api/auth/login` handles sign-in. Start the supplier service on port 8002 and the Incident API on port
8001, then run the backoffice with `npm run dev` from `uis/backoffice`.
Override the API targets with `SUPPLIER_API_PROXY_TARGET` and
`INCIDENT_API_PROXY_TARGET` when the services run elsewhere. The older
`API_PROXY_TARGET` remains supported for the Incident API. Leave the login
form's API URL blank to use the proxy; an absolute URL overrides it.

Run the smoke check only against an isolated, seeded Supplier API. Before
starting it, point `SUPPLIER_DB_PATH` at a new temporary database and configure
`JWT_SECRET_KEY`, `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD`, and
`IDENTITY_SERVICE_TOKEN`. On the Incident API set `HC_INCIDENT_IDENTITY_API_URL`
to this supplier service and `HC_INCIDENT_IDENTITY_SERVICE_TOKEN` to the same
service token. With both APIs and the backoffice running, run from the repo root:

```bash
SMOKE_ADMIN_EMAIL="$BOOTSTRAP_ADMIN_EMAIL" SMOKE_ADMIN_PASSWORD="$BOOTSTRAP_ADMIN_PASSWORD" \
  node scripts/e2e-smoke.mjs
```

`BACKOFFICE_URL` defaults to `http://127.0.0.1:3000`. The check verifies HTML
versus JSON routing, authentication, incident sample access, and creates,
updates, suspends, reactivates, and deletes its own supplier record.

To use pip rather than uv, install with `pip install -r requirements.txt`.

Run these commands from `services/supplier-directory-api`. Supplier records are
stored in `supplier_directory.json` using TinyDB and persist across restarts.
Set `SUPPLIER_DB_PATH` to use a different file (for example, a mounted durable
volume in a deployment). The default database file is local runtime data and
should not be committed as application source or treated as production backup.

## Endpoints

| Method   | Path                       | Description                                                             |
| -------- | -------------------------- | ----------------------------------------------------------------------- |
| `GET`    | `/`                        | Supplier directory web interface                                        |
| `GET`    | `/health`                  | Health check                                                            |
| `GET`    | `/suppliers`               | List suppliers (filters: `?country=`, `?category=`, `?status=`)         |
| `POST`   | `/suppliers`               | Register a new supplier                                                 |
| `GET`    | `/suppliers/{id}`          | Get supplier detail                                                     |
| `PATCH`  | `/suppliers/{id}`          | Update supplier fields                                                  |
| `POST`   | `/suppliers/{id}/activate` | Activate a supplier                                                     |
| `POST`   | `/suppliers/{id}/suspend`  | Suspend a supplier                                                      |
| `DELETE` | `/suppliers/{id}`          | Permanently delete a supplier (admin only)                              |
| `POST`   | `/users`                   | Register a USER and linked TinyDB profile (invitation required)         |
| `GET`    | `/users`                   | List users (ADMIN only)                                                 |
| `GET`    | `/users/{id}`              | Read own account or any account as ADMIN                                |
| `PUT`    | `/users/{id}`              | Update own email/password or any account as ADMIN                       |
| `DELETE` | `/users/{id}`              | Delete own account or another account as ADMIN                          |
| `GET`    | `/profiles/me`             | Read the authenticated user's profile                                   |
| `PUT`    | `/profiles/me`             | Update the authenticated user's profile                                 |
| `POST`   | `/auth/login`              | Login with JSON `email`/`password` or OAuth2 form (`username` is email) |
| `GET`    | `/auth/me`                 | Read current identity and linked profile                                |
| `GET`    | `/auth/validate`           | Internal token lookup (requires identity service header)                |
| `POST`   | `/auth/forgot-password`    | Request a password reset email (always returns 202 — anti-enumeration)  |
| `POST`   | `/auth/reset-password`     | Reset password using a token from the email link                        |
| `POST`   | `/auth/change-password`    | Change the authenticated user's password (requires current password)    |

All `/suppliers/*` routes require a valid bearer token. User registration is
fail-closed: `REGISTRATION_SECRET` must be configured, and requests must include
the matching `X-Registration-Secret`. If the server secret is not configured,
registration returns `503`; a missing or incorrect request secret returns `403`.
Rejected requests do not create accounts. Registration always creates the
`user` role regardless of any submitted role value. `/users` list is
ADMIN-only; account/profile changes are restricted to the owner or an ADMIN.
Login accepts JSON `{"email": "...", "password": "..."}` as well as OAuth2
form fields `username` (email) and `password`. Use `/docs` to try the
registration → login → `/auth/me` → profile workflow.

## Business Rules

- **Currency by country:** USA → USD, UK → GBP. Inconsistent combinations are rejected.
- **Rate traceability:** Every `monthly_rate` update records a new `updated_at` timestamp for audit trail (Claire's compliance requirement).
- **Suspension versus deletion:** Suspend a supplier to preserve its history. Admin-only deletion permanently removes the record.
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

## Authentication operations and limits

The safe `.env.example` lists all authentication settings, but its placeholder
values are not production credentials. Generate unique, strong values for each
deployment and provide them only through deployment environment variables (or
a protected local `.env`, never committed):

| Variable                                             | Purpose                                                                             |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------- |
| `JWT_SECRET_KEY`                                     | JWT signing key (at least 32 characters)                                            |
| `ACCESS_TOKEN_EXPIRE_MINUTES`                        | Token lifetime (default 30)                                                         |
| `REGISTRATION_SECRET`                                | Required for user sign-up                                                           |
| `IDENTITY_SERVICE_TOKEN`                             | Shared secret for the Incident API service connection                               |
| `BOOTSTRAP_ADMIN_EMAIL` / `BOOTSTRAP_ADMIN_PASSWORD` | One-time admin bootstrap (set both or neither)                                      |
| `PASSWORD_RESET_SECRET`                              | Signing key for password-reset tokens (at least 32 characters)                      |
| `PASSWORD_RESET_EXPIRE_MINUTES`                      | Reset token lifetime (default 15)                                                   |
| `PASSWORD_RESET_RATE_LIMIT_MAX`                      | Max reset requests per email per window (default 3)                                 |
| `PASSWORD_RESET_RATE_LIMIT_MINUTES`                  | Rate-limit window in minutes (default 5)                                            |
| `RESEND_API_KEY`                                     | Resend email delivery API key (required for production; logs to console when unset) |
| `EMAIL_FROM` / `EMAIL_FROM_NAME`                     | Sender address and display name for outgoing emails                                 |
| `FRONTEND_BASE_URL`                                  | Frontend base URL used to build password-reset links in emails                      |

Initial admin bootstrap is idempotent and never overwrites or promotes an
existing account. Configure both bootstrap values together; on API startup,
the account is created as an ADMIN only when that email is not already
registered. Sign-up always creates a USER. The API refuses to start when
`JWT_SECRET_KEY` is missing or shorter than 32 characters. `User`
and `Profile` records are stored in the same TinyDB file as supplier data;
passwords are bcrypt hashes only. Back up the durable file, restrict its file
permissions, and run exactly one Supplier API process as the sole writer:
TinyDB JSON storage is not safe for multi-process/multi-host writers.

For the Incident API, configure `HC_INCIDENT_IDENTITY_API_URL` and
`HC_INCIDENT_IDENTITY_SERVICE_TOKEN` to match the Supplier API's
`IDENTITY_SERVICE_TOKEN`. Each incident request validates its bearer token
against this authority with a 3-second timeout; failures fail closed. Incident
analysis/export/sample are ADMIN-only and cached per admin in process memory,
so cache data is lost on restart and requires a single incident worker. The
existing dashboards/backoffice do not yet authenticate and protected API
calls will fail until frontend token integration is delivered. This setup is
not by itself evidence of HIPAA or UK GDPR compliance.

### Password Reset Flow

The password-reset feature uses the following endpoints:

1. **`POST /auth/forgot-password`** — Accepts `{"email": "..."}` and always returns `202 Accepted` to prevent user enumeration. If the email exists and the rate limit is not exceeded, a single-use token is generated and sent via Resend email. If `RESEND_API_KEY` is unset, the email is logged to the console instead.
2. **`POST /auth/reset-password`** — Accepts `{"token": "...", "new_password": "..."}`. Validates the token, checks per-IP rate limits (5 attempts per 15 minutes), and updates the password. Returns `422` for invalid/expired tokens and `429` for rate-limit violations.
3. **`POST /auth/change-password`** — Authenticated endpoint. Accepts `{"current_password": "...", "new_password": "..."}`. Verifies the current password before updating. Rate-limited to 3 changes per 5 minutes per user.

Password-reset tokens are single-use, hashed with SHA-256 before storage, and
expire after `PASSWORD_RESET_EXPIRE_MINUTES`. Expired and used tokens are
cleaned automatically. The `FRONTEND_BASE_URL` setting controls the base URL
used in the reset email link (e.g. `https://app.healthcore.com/reset-password?token=...`).
