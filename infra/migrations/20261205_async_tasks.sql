CREATE TABLE IF NOT EXISTS async_task_requests (
    task_id VARCHAR(36) PRIMARY KEY,
    owner_id VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS async_task_dead_letters (
    id BIGSERIAL PRIMARY KEY,
    task_id VARCHAR(36) NOT NULL,
    attempt INTEGER NOT NULL,
    error_message TEXT NOT NULL,
    failed_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_async_dead_letter_attempt UNIQUE (task_id, attempt)
);