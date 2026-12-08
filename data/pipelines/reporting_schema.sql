CREATE SCHEMA IF NOT EXISTS reporting;

CREATE TABLE IF NOT EXISTS reporting.weekly_location_performance (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    location_id text NOT NULL,
    country text NOT NULL,
    week_start date NOT NULL,
    total_purchase_cost numeric NOT NULL DEFAULT 0,
    total_waste_cost numeric NOT NULL DEFAULT 0,
    waste_ratio numeric NOT NULL DEFAULT 0,
    stockout_events_count integer NOT NULL DEFAULT 0,
    price_alert_events_count integer NOT NULL DEFAULT 0,
    currency text NOT NULL,
    computed_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (location_id, week_start)
);

CREATE TABLE IF NOT EXISTS reporting.pipeline_runs (
    run_id uuid PRIMARY KEY,
    started_at timestamptz NOT NULL,
    finished_at timestamptz,
    records_processed integer NOT NULL DEFAULT 0,
    status text NOT NULL,
    errors jsonb NOT NULL DEFAULT '[]'::jsonb,
    week_start date NOT NULL,
    records_extracted integer NOT NULL DEFAULT 0,
    duplicate_count integer NOT NULL DEFAULT 0,
    rejected_count integer NOT NULL DEFAULT 0,
    rows_loaded integer NOT NULL DEFAULT 0,
    trigger text NOT NULL,
    source_hash text
);