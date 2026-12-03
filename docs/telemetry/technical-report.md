# HealthCore Telemetry Technical Report

## Scope

This report documents the implementation of the HealthCore inventory telemetry storage milestone. It covers the capture contract, batch ingestion API, PostgreSQL storage, mandatory inventory events, privacy controls, validation evidence, and remaining operational considerations.

## Implementation

The backoffice emits telemetry through `uis/backoffice/lib/telemetry.ts`. Events use a queue, batching, `sendBeacon` delivery when available, and retry behavior for failed batches. `POST /telemetry/events` validates every event independently and stores accepted events with one bulk insert.

`telemetry_events` is append-only and stores:

- UTC event timestamp
- Service name
- Event type
- Severity level
- Optional numeric value
- JSONB tags containing validated properties and envelope identifiers

The API does not expose update or delete operations for stored events.

## Contract and Mandatory Metrics

The implementation supports five mandatory inventory events:

- `inbound_order_created`
- `outbound_order_created`
- `stock_threshold_triggered`
- `direct_stock_edit_rejected`
- `supply_expiry_flagged`

The catalogue also supports 12 identified opportunity events across authentication, performance, errors, navigation, and operations. The complete catalogue and hypotheses are in `docs/telemetry/event-schemas.json` and `docs/telemetry/telemetry-plan.md`.

## Privacy and Healthcare Safeguards

Telemetry is limited to supplies, inventory actions, approved operational identifiers, and technical events. The event allowlists reject unexpected properties and forbidden keys such as email, name, password, token, diagnosis, and medical record identifiers.

Operator identity is represented by a pseudonymous UUID. Event properties never contain patient identifiers or clinical notes. The implementation preserves the inventory-only data boundary established by the HealthCore briefing.

## Storage Validation

The live Supabase database was reconciled through Alembic revision `0004_supply_expiry_date`. It has the telemetry table and a live mixed batch returned `received: 2`, `stored: 1`, and `rejected: 1`. The valid event was persisted and the invalid event was not stored.

The API suite and focused telemetry suite verify envelope validation, individual rejection, single bulk insert behavior, and tag/value mapping.

## Inventory Completion

Supply records include an optional ISO-8601 expiry date. `GET /inventory/expiry-alerts` evaluates active supply stock and emits `supply_expiry_flagged` only when expiry falls within 30 days.

`POST /inventory/products/{supply_id}/direct-stock-edit` rejects direct stock mutation and emits `direct_stock_edit_rejected`. It does not change stock or create an inventory movement.

## Submission Verification

Run:

```bash
cd services/api
uv run pytest -q tests/test_inventory.py tests/test_telemetry.py
uv run pytest -q
uv run alembic current
```

The optional PostgreSQL concurrency suite requires a dedicated `INVENTORY_TEST_DATABASE_URL` and is intentionally not a normal suite prerequisite.

## Operational Notes

- Supabase/Alembic state must be reviewed before migration `0004_supply_expiry_date`.
- Migration history is explicit: API startup does not apply schema changes.
- Batch delivery remains the recommended aggregation mechanism for navigation and dashboard events.
- Threshold and expiry events are eligible for immediate streaming in production consumers.
