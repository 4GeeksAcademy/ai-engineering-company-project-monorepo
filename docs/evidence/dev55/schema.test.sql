CREATE SCHEMA reporting;

CREATE TABLE telemetry_events (
    timestamp TIMESTAMPTZ NOT NULL,
    service TEXT,
    event_type TEXT NOT NULL,
    level TEXT,
    value NUMERIC,
    message TEXT,
    tags JSONB
);

CREATE TABLE reporting.pipeline_runs (
    run_id UUID PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ,
    records_processed INTEGER NOT NULL,
    status TEXT NOT NULL,
    errors JSONB NOT NULL,
    week_start DATE NOT NULL,
    records_extracted INTEGER NOT NULL,
    duplicate_count INTEGER NOT NULL,
    rejected_count INTEGER NOT NULL,
    rows_loaded INTEGER NOT NULL,
    trigger TEXT NOT NULL,
    source_hash TEXT
);

CREATE TABLE reporting.weekly_location_performance (
    location_id TEXT NOT NULL,
    country TEXT NOT NULL,
    week_start DATE NOT NULL,
    total_purchase_cost NUMERIC NOT NULL,
    total_waste_cost NUMERIC NOT NULL,
    waste_ratio NUMERIC NOT NULL,
    stockout_events_count INTEGER NOT NULL,
    price_alert_events_count INTEGER NOT NULL,
    currency TEXT NOT NULL,
    computed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (location_id, week_start)
);