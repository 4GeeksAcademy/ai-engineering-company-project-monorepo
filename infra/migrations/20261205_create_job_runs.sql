CREATE TABLE IF NOT EXISTS job_runs (
    id BIGSERIAL PRIMARY KEY,
    job_name VARCHAR(255) NOT NULL,
    target_date DATE NOT NULL,
    status VARCHAR(32) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ,
    error TEXT,
    CONSTRAINT uq_job_runs_job_name_target_date UNIQUE (job_name, target_date),
    CONSTRAINT chk_job_runs_status
        CHECK (status IN ('pending', 'processing', 'completed', 'failed'))
);

CREATE INDEX IF NOT EXISTS idx_job_runs_job_name_target_date
    ON job_runs (job_name, target_date);
