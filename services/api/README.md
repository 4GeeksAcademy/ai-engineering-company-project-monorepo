# HealthCore API

FastAPI app includes PHI-free incident analysis endpoints, a persistent supplier directory, authenticated medical-supply inventory, and bearer-token authentication. HTTP caching behavior and tradeoffs are documented in [`../../CACHING_REPORT.md`](../../CACHING_REPORT.md). Users and linked profiles remain in TinyDB; inventory uses a separate SQLModel/PostgreSQL database and does not create a SQL user table. HTTP response contracts are audited in [`../../docs/serialization-audit.md`](../../docs/serialization-audit.md).

## Policy knowledge assistant

Authenticated coordinators can submit `{ "question": "..." }` to `POST /knowledge/query`; the response contains only `{ "answer": "..." }`. The endpoint calls the shared `data.pipelines.rag.query()` function and never exposes vector results or scores. The assistant indexes only the synthetic policy corpus in `docs/company-knowledge-base/` and must not be used with patient-identifying questions or data.

Set distinct 4Geeks-provided model IDs and credentials in the ignored API `.env`: `RAG_EMBEDDING_MODEL`, `RAG_EMBEDDING_API_KEY`, optional `RAG_EMBEDDING_BASE_URL`, `RAG_GENERATION_MODEL`, `RAG_GENERATION_API_KEY`, and optional `RAG_GENERATION_BASE_URL`. Embedding and generation model IDs must differ. Compose starts local Qdrant at `http://qdrant:6333`; after the API and Qdrant are running, index from the API container with `docker compose exec api uv run --project /app/services/api python -c 'from data.process.rag import setup; print(setup())'`. The collection name is `healthcore_knowledge`; setup replaces the development collection and currently creates 32 chunks. See [`../../docs/rag/rag-design.md`](../../docs/rag/rag-design.md) for chunking, score threshold, evaluation, and limitations.

Run the mocked regression tests with `uv run --project services/api python -m pytest services/api/tests/test_knowledge.py tests/pipelines/test_rag.py`. After indexing against configured models, measure retrieval with `uv run --project services/api python -m data.eval.evaluate_rag`.

## Telemetry capture

`POST /telemetry/events` accepts `{ "events": [...] }` batches of standard telemetry envelopes and returns `{ "received": N, "stored": M, "rejected": R }`. Events are validated individually against the Phase 1 schema; valid events are inserted in one PostgreSQL bulk operation while invalid events are counted and skipped. The `telemetry_events` table is append-only and stores event time, service, type, severity, optional numeric value, and JSONB tags. Tags contain the validated event properties plus `eventId`, `sessionId`, `userId`, `schemaVersion`, and `requestId`; the user ID must remain pseudonymous. Never send email, names, passwords, tokens, medical record identifiers, diagnoses, clinical notes, or raw request data.

Apply additive schema revisions only through the reviewed Alembic deployment process (`uv run alembic upgrade head`) after confirming the target database and its current schema. API startup does not create or migrate these tables. Do not apply migrations to a shared or production Supabase database without explicit approval and schema reconciliation.

`GET /inventory/expiry-alerts` evaluates supply expiry dates against a 30-day window and emits `supply_expiry_flagged` events for stock at clinics. `POST /inventory/products/{supply_id}/direct-stock-edit` is a rejection-only traceability endpoint: it records `direct_stock_edit_rejected` and never changes stock. Supply records accept an optional ISO-8601 `expiry_date`.

## Async reporting tasks

Set `REDIS_URL=redis://localhost:6379/0` in the local environment. From the repository root, Redis, Celery worker, and Flower can be started with:

```sh
SECRET_KEY="local-development-only-value" docker compose up --build redis worker flower
```

The worker is independent of FastAPI. Stop it with `docker compose stop worker`; it can be restarted with `docker compose up -d worker`. Flower is available at `http://localhost:5555`. Do not expose Flower publicly without authentication and network controls.

The existing reporting pipeline request is now asynchronous:

- `POST /reporting/pipeline-runs?month_start=YYYY-MM-DD` returns `202 Accepted` with a `task_id`.
- `GET /tasks/{task_id}` returns `pending`, `started`, `success`, or `failure` plus the result when available.
- Queue messages contain only a normalized month identifier.
- Tasks retry with exponential backoff and after three retries terminal failures are recorded in `task_dead_letters`.

Apply `0007_task_dead_letters` through Alembic before using PostgreSQL DLQ persistence:

```sh
cd services/api
uv run alembic upgrade head
```

## Run

From this directory:

```sh
uv sync --extra test
cp .env.example .env
# Replace SECRET_KEY with a random value of at least 32 characters; do not commit .env.
set -a && . ./.env && set +a
uv run seed
uv run uvicorn main:app --reload
```

Authentication requires `SECRET_KEY` and accepts `ACCESS_TOKEN_EXPIRE_MINUTES` (default: 30). Generate a strong signing key for local use, for example with `openssl rand -hex 32`; never use a sample/test value in a deployed environment. The API intentionally has no built-in signing-key fallback.

TinyDB stores local accounts and profiles at `services/api/data/suppliers.json` by default. To preserve local accounts outside the checkout, set `TINYDB_PATH` to a private, persistent file path before starting the API (for example, `$HOME/.local/share/healthcore/healthcore.json`). Treat this file as sensitive and do not commit or share it. The setting affects TinyDB only; it does not change `DATABASE_URL` or migrate database contents.

Public registration is `POST /users` with `email`, `password`, `name`, and optional `phone`/`address`. New accounts receive the `user` role; registration cannot set role or account status. Log in with `POST /auth/login`, then send `Authorization: Bearer <access_token>` to protected endpoints. User listing and role/account-status changes require an admin; users may access their own user record, credentials, and `/profiles/me`, while cross-user access is forbidden unless the caller is an admin.

All supplier operations and both incident-analysis operations require bearer authentication. The public `uis/website` must not rely on these internal authenticated endpoints. The interactive API documentation is available at `/docs` while the server is running.

On API startup, the idempotent seeder inserts any missing context suppliers, so a fresh directory is populated without a separate setup step. TinyDB writes supplier records to `services/api/data/suppliers.json`. Run `uv run seed` to restore any missing context suppliers later; it does not duplicate existing records by name.

### Password recovery and change

`POST /auth/forgot-password` accepts `{ "email": "..." }` and always returns the same confirmation message whether or not an active account exists. For known active users it creates a 30-minute reset token, stores only its SHA-256 digest in TinyDB, and sends the reset URL using Resend. `POST /auth/reset-password` accepts `{ "token": "...", "new_password": "..." }`; a valid token succeeds once and expired, unknown, or reused tokens return 400. Authenticated users change their password through `POST /auth/change-password` with `{ "current_password": "...", "new_password": "..." }`.

Configure `RESEND_API_KEY`, `RESEND_FROM_EMAIL`, and `BACKOFFICE_URL` in the API process environment or its ignored `.env` file. Use `http://localhost:3001` for local Compose, set the public Codespaces URL when developing there, and set the production HTTPS URL for deployment. Resend requires an allowed/verified sender according to the account's current sending policy. Never commit credentials. The API responds generically on email-provider failures and does not log reset links or tokens; a failed delivery invalidates that reset token. Local automated tests mock delivery. To verify actual delivery, configure the Resend variables, register an account at an address that can receive mail, request a reset from the backoffice, follow the emailed link within 30 minutes, and sign in with the new password. Reset tokens are stored in a dedicated TinyDB table in the local JSON database; use a transactional/concurrency-safe database for multi-worker production deployment.

The service layout keeps the FastAPI entry point (`main.py`), SQLModel tables and supplier schemas (`models.py`), auth request/response models (`models_auth.py`), and database module (`database.py`) at the service root. Endpoint modules and seed commands are under `routes/`; keep domain-specific, explicit imports in their owning modules (for example, `routes/seed_incidents.py`) rather than coupling them to the supplier seeder.

### Inventory database (local/test only until configured)

Inventory routes require a PostgreSQL-compatible `DATABASE_URL`; the API will fail with a clear configuration error when a protected inventory request attempts to create a DB session without it. TinyDB remains the authentication and user store. New TinyDB users receive a stable `user_uuid`; existing users receive one on first lookup, persisted without changing their integer IDs or token subjects.

Set `DATABASE_URL` in the local `.env` to an isolated disposable PostgreSQL database before using inventory routes. Do not use a shared or production Supabase URL for local tests/schema setup. The production database migration policy is recorded in [`PRODUCTION_MIGRATIONS.md`](./PRODUCTION_MIGRATIONS.md): Alembic revisions are the sole production schema-change mechanism; migrations are explicit release steps, never API startup behavior. Alembic is configured with a manually reviewed clean-install initial revision (`0001_initial_inventory`); it was verified on disposable local PostgreSQL 16 with no ORM metadata drift. That revision is not an adoption migration for an existing database. Inspect and reconcile any existing target before use. SQLModel metadata creation remains limited to isolated local/test databases; normal API startup does not connect to PostgreSQL, create inventory schema, or seed inventory movements.

After local schema setup, create an active TinyDB user and explicitly run `uv run seed-inventory` to add the context's six supplies, four deliveries, and three consumptions. The seeder uses that user's persisted `user_uuid`, adds only missing seed rows, and never runs during API startup. `.env.example` still needs a `DATABASE_URL` placeholder; the inventory setup command is intentionally not part of the regular startup sequence.

The `/inventory` API exposes authenticated product list/create/detail, inbound and outbound movements, and combined movement history. Stock is derived from deliveries minus consumptions. Outbound requests lock the matching supply row within a transaction on PostgreSQL to serialize availability checks. Inventory route tests use an isolated in-memory SQLite override. The opt-in PostgreSQL integration test in `tests/test_inventory_postgres.py` passed against a disposable local PostgreSQL 16 container on 2026-10-09; it confirmed that only one of two competing consumption requests could spend the available stock. This is focused concurrency evidence, not production migration or deployment validation.

The backoffice uses a same-origin proxy. Set `API_SERVER_URL` for the backoffice server if the API is not reachable at `http://127.0.0.1:8000` from that server.

### Incident manager (local/test only until approved)

The authenticated incident manager is available under `/api/incident-manager`. It uses the configured inventory PostgreSQL database and keeps incident text out of TinyDB, logs, and the legacy aggregate-analysis responses. Apply schema changes only to an isolated local/test database with the explicit Alembic command:

```sh
uv run alembic upgrade head
```

Revision `0002_incident_manager` is additive after the inventory revision. Do not use SQLModel `create_all()` or apply this migration to a shared/production database without a reviewed migration plan and approval. The existing initial inventory revision is not a baseline/adoption migration for an existing database.

Import the anonymized historical CSV only when explicitly requested, after the target database is confirmed isolated:

```sh
INCIDENT_IMPORT_KEY="<stable random key>" uv run seed-incidents /path/to/anonymized-incidents.csv
```

Keep `INCIDENT_IMPORT_KEY` (at least 32 characters) outside source control and stable for every rerun against the same imported data; it HMACs the source incident ID so the raw ID is not stored. A changed key will not match earlier imports. The command reuses the shared analyzer's CSV validation and requires the briefing's exact 100-row sample totals and branch distribution before writing. It reports inserted, duplicate, and invalid counts plus invalid rule counts only; it never prints row values. A mismatched CSV is rejected before the transaction. It is not run during API startup. Historical closed rows map to `resolved`; the source CSV does not specify their corrective actions.

The incident create form prominently warns staff not to enter patient-identifying data. No patient name, date of birth, medical record number, contact detail, or patient ID is modeled. The manager's critical flag is an explicit staff classification because HealthCore's criticality criteria are not specified; define and approve that policy before relying on the country summary operationally.
