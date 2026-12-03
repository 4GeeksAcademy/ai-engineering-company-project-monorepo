# HealthCore Monthly Supply Performance Data Pipeline Design

## Current State

HealthCore currently captures operational telemetry in the `telemetry_events` PostgreSQL table. The existing capture contract stores the UTC `timestamp`, `event_type`, fixed `service`, `level`, optional numeric `value`, and JSONB `tags`. The mandatory inventory event types are `inbound_order_created`, `outbound_order_created`, `stock_threshold_triggered`, and `supply_expiry_flagged`. The ingestion API validates individual events and provides partial-acceptance counts.

The existing `GET /telemetry/report` and `services/telemetry/analysis.py` provide engineering visibility: event volume, error rates, and latency. They serve engineering troubleshooting and do not produce monthly stakeholder KPIs.

## Business Gap

Dr. Okonkwo and Claire need a board-ready monthly rollup comparing supply cost and stockout and expiry risk across HealthCore's 12 US and UK clinics. The technical report cannot answer this reliably because it is grouped for engineering use and is not built around a clinic-month grain or the four HealthCore board KPIs.

## Pipeline Purpose

Produce the **Monthly Clinic Supply Performance Report** for Dr. Okonkwo and Claire each month: calculate `total_supply_cost`, `supply_consumption_count`, `critical_stockout_count`, and `expiry_risk_count` for every clinic and country from the mandatory `inbound_order_created`, `outbound_order_created`, `stock_threshold_triggered`, and `supply_expiry_flagged` telemetry metrics.

## Extraction Format

The source is `telemetry_events`, read-only. Relevant rows will be loaded by UTC timestamp range and event type:

- `inbound_order_created` for purchased supply cost
- `outbound_order_created` for supply consumption volume
- `stock_threshold_triggered` for critical stockout frequency
- `supply_expiry_flagged` for expiry risk batches

Each source row arrives as a PostgreSQL record with `timestamp`, `event_type`, `level`, `value`, and JSONB `tags`. The pipeline extracts operational dimensions from `tags`: `clinic_id`, `country`, `product_id`, `product_category`, `quantity`, `department`, `order_id`, and the additive `unit_cost` or `total_cost` field required for inbound purchasing cost.

The scheduled run will process the prior or manually requested UTC calendar month. Incremental extracts will use `timestamp >= month_start AND timestamp < next_month_start`. A late-event backfill will retain the event timestamp, recompute the affected month, and log the invalidating run. Scheduled monthly output must be ready by the first working day of the month.

No patient-level table is joined. No patient identifier, diagnosis, or clinical note is included in extraction, transformation, or output.

## Data Flow

```mermaid
flowchart LR
    A[telemetry_events source] --> B[Extract task]
    B --> C[Transform task]
    C --> D[Load task]
    D --> E[(reporting.monthly_clinic_supply_performance)]

    subgraph Extract
        B --> B1[SQL timestamp range and event_type filter]
        B1 --> B2[Pandas source records]
    end

    subgraph Transform
        C --> C1[UTC month_start and clinic grouping]
        C1 --> C2[Cost sums and event counts]
        C2 --> C3[currency USD or GBP]
    end

    subgraph Load
        D --> D1[Transaction and upsert]
        D1 --> D2[pipeline_runs audit record]
    end
```

### Extraction

The extract task executes only relevant SQL predicates: UTC month bounds and `event_type IN (...)`. It never loads the full `telemetry_events` table. It returns only the four mandatory event types and the tags needed for the four KPIs.

### Transformation

Pandas converts `timestamp` to timezone-aware UTC datetime values before deriving `month_start`. Event `eventId` values are deduplicated before aggregation. Clinic and country are read from tags. Inbound cost is summed from the approved cost field. Outbound consumption, threshold, and expiry events are counted. Each clinic-month output uses the country's currency: `USD` for US clinics and `GBP` for UK clinics. Currencies are never summed together.

### Load

The load task writes one row per `clinic_id`/`month_start` into `reporting.monthly_clinic_supply_performance`. The load uses the table's unique constraint and is transactional. `pipeline_runs` records the run outcome and checkpoint.

## Destination Tables

The exact primary output table is:

- `reporting.monthly_clinic_supply_performance`

Required schema:

| Column | Data type | Meaning |
| --- | --- | --- |
| `id` | UUID | System row identifier |
| `clinic_id` | text | Clinic aggregate key |
| `country` | text | US or UK |
| `month_start` | date | First UTC day of the month |
| `total_supply_cost` | numeric | Monthly purchased supply cost |
| `supply_consumption_count` | integer | Monthly outbound consumption event count |
| `critical_stockout_count` | integer | Monthly threshold-triggered event count |
| `expiry_risk_count` | integer | Monthly expiry-risk batch count |
| `currency` | text | USD or GBP |
| `computed_at` | timestamptz | Time the current run computed the row |

The execution log is:

- `reporting.pipeline_runs`

It is an audit table, not a KPI result table.

## Idempotency and Failure Handling

### Duplicate source events

`eventId` is the source deduplication key. Ingestion should preserve an existing row when the same `eventId` arrives again. The pipeline will deduplicate `eventId` in the extract/transform stage before aggregation. If one duplicate has a later receive timestamp, the reporting pipeline uses the source row's UTC event `timestamp` and its immutable stored tags rather than double-counting an action.

### Re-run after load failure

Load uses a single PostgreSQL transaction and `INSERT ... ON CONFLICT (clinic_id, month_start) DO UPDATE`. If a run writes only some rows and then times out, the transaction rolls back in the database. If a partial commit is ever visible from an external database adapter, the rerun replaces every row for the same month window with recomputed values. The rerun cannot create duplicates because `(clinic_id, month_start)` is unique.

### Source updates and late events

Source telemetry is append-oriented, but an existing event may be corrected or resent with the same `eventId`. Corrections are handled by deduplicating on `eventId`, selecting the latest valid source record for that event, recomputing the affected `month_start`, and upserting that clinic-month row. The run log records this as a recomputation/backfill reason and retains the previous published value only in the log/audit history, not as an overwritten audit event.

### Checkpoints and database outage

Before extraction, the run creates a `pipeline_runs` record with `Running` status and `extract_start`. Each phase updates one `checkpoint` field. If Supabase becomes unavailable during load, PostgreSQL transaction rollback prevents partial KPI state. The next run resumes from the captured source window and reloads all rows for that window. It does not increment counters by the number of rows already processed.

## Execution Log

The `reporting.pipeline_runs` table or equivalent run record will contain at least:

| Field | Data type | Why it is necessary |
| --- | --- | --- |
| `run_id` | UUID | Correlates Prefect state, source IDs, retries, and manual/scheduled trigger history |
| `started_at` | timestamptz | Establishes run cadence and elapsed auditability |
| `finished_at` | timestamptz | Shows when output became available or a run failed |
| `window_start` | timestamptz | Proves exactly which source window was recomputed |
| `window_end` | timestamptz | Defines the exclusive UTC upper bound |
| `status` | text | Distinguishes Running, Completed, or Failed runs |
| `checkpoint` | text | Reconstructs whether failure occurred during extract, transform, or load |
| `records_processed` | integer | Detects unexpected empty or partial runs |
| `rows_loaded` | integer | Verifies how many clinic-month aggregates were published |
| `error` | text or null | Stores a safe, redacted operational failure reason without PHI |
| `trigger_type` | text | Separates scheduled, manual, backfill, and retry executions |

The log will also retain `source_event_count` and `deduplicated_event_count` in implementation if they fit the minimum audit schema. This makes data-loss, duplication, and capture-gap investigations traceable.

## Observability and Recoverability

- A heartbeat row is created for each completed or failed run. Zero relevant source events can be distinguished from a failed extraction by `checkpoint`, `status`, `records_processed`, and source counts.
- `requestId` and `run_id` correlate individual ingestion requests with downstream transformations.
- Active clinics, event volume, and run success are compared to detect capture gaps rather than treating a naturally quiet Sunday as pipeline failure.
- The browser may retain a bounded offline telemetry queue, but idempotency belongs to the server: the existing `eventId` deduplication and pipeline upsert remain the guarantees.
- Transmission retries use the existing batch ingest response. A persisted duplicate returns the same success/result semantics, while transport failures are retried from the client without generating a new event ID.
- Scheduled and manual runs use a window lock and `run_id` in `pipeline_runs`. A run for the same window checks and coalesces or rejects a concurrent run before load.

## Prefect Mapping

### Main flow

`monthly_clinic_supply_performance_flow(month_start: date | None, trigger_type: str)` orchestrates the complete scheduled or manual run.

Relevant states:

- `Running`: run and window are registered.
- `Completed`: extraction, transformation, and transactional load all succeeded.
- `Failed`: a task raises after a safe redacted error is logged.

### Subflows

1. `extract_monthly_clinic_supply_telemetry_subflow(window_start, window_end)` — executes the source extraction task and returns only mandatory supply telemetry events.
2. `transform_monthly_clinic_supply_kpis_subflow(rows, window_start, window_end)` — executes KPI transformation and returns clinic-month rollup records.
3. `load_monthly_clinic_supply_rollup_subflow(run_id, rows)` — executes the transactional upsert and returns the number of KPI rows loaded.
4. `save_monthly_clinic_supply_evaluation_subflow(run_id, rows)` — writes an optional local evaluation snapshot and does not block reporting load success.

### Tasks

1. `register_reporting_run_task(run_id, window_start, window_end, trigger_type)` — starts the execution log and establishes the window lock.
2. `extract_telemetry_events_task(window_start, window_end)` — queries only the four source event types and returns source records for transformation.
3. `transform_clinic_month_task(events)` — deduplicates event IDs, converts timestamps to UTC, derives `month_start`, sums costs, counts consumption/stockout/expiry events, and assigns currency.
4. `load_clinic_month_rollup_task(rows, run_id)` — opens one transaction and upserts by `(clinic_id, month_start)`.
5. `finalize_reporting_run_task(run_id, status, counts, checkpoint, error)` — closes the run audit record.

A backfill flow may reuse the extract, transform, and load tasks with an explicit historical month window.

### Prefect blocks

- `Supabase database connection block` — stores the PostgreSQL connection to `telemetry_events` and the `reporting` schema.
- `PostgreSQL credentials block` — separates credentials from flow source and CI configuration.
- `Schedule configuration block` — stores the monthly UTC cadence and the first-working-day execution policy.
- `Notifications block` — sends Failed-state alerts without including source rows or PHI.

## CLI and Schedule

Run the implementation directly with:

```bash
REPORT_MONTH_START=2026-12-01 python data/pipelines/pipeline.py
```

The business reporting cycle is monthly; schedule the flow with a first-calendar-day window and UTC bounds in Prefect, with manual triggers supported by `POST /reporting/pipeline-runs`.

## Reporting Endpoints

These endpoints remain separate from `services/telemetry/` and `GET /telemetry/report`.

| Endpoint | Responsibility | Planned implementation |
| --- | --- | --- |
| `GET /reporting/pipeline-runs/latest` | Status and metadata of the latest reporting pipeline run | Calls `data/pipelines/get_latest_reporting_run()` |
| `POST /reporting/pipeline-runs` | Starts or coalesces a manual pipeline run | Calls `data/pipelines/run_monthly_clinic_supply_performance()` |
| `GET /reporting/monthly-clinic-supply-performance` | Returns all clinics for an optional month | Calls `data/pipelines/get_monthly_clinic_supply_performance(month_start)` |

`month_start` defaults to the most recent computed month. The KPI endpoint reads `reporting.monthly_clinic_supply_performance` only; it does not execute transformation work or query `telemetry_events` on every request.

## Application Integration Boundary

- `services/reporting/` owns request validation, authentication, and response serialization.
- `data/pipelines/` owns flow/task orchestration, extraction, Pandas transformation, load, and run-log updates.
- Reporting endpoints import pipeline functions or trigger the Prefect flow; they do not contain ETL logic.
- `telemetry_events` remains source-only. `GET /telemetry/report` remains the separate engineering operational report and is not modified.

## Business Constraints

No output row, endpoint response, or pipeline log contains patient identifiers, diagnoses, or real or simulated PHI. The dimensions remain clinic and department. US and UK currency values remain separate; this design does not perform foreign-exchange conversion.
