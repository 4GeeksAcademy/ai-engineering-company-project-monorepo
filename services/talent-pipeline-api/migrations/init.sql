-- HealthCore Talent Pipeline Tracker — PostgreSQL Schema
-- Run this against an empty database to bootstrap all tables.

-- ── Users ───────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    email           VARCHAR(255) UNIQUE NOT NULL,
    display_name    VARCHAR(255) NOT NULL,
    role            VARCHAR(50) NOT NULL DEFAULT 'recruiter',
    hashed_password VARCHAR(255) NOT NULL,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      DOUBLE PRECISION NOT NULL DEFAULT EXTRACT(EPOCH FROM NOW()),
    updated_at      DOUBLE PRECISION
);

-- ── Positions ───────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS positions (
    id              SERIAL PRIMARY KEY,
    title           VARCHAR(255) UNIQUE NOT NULL,
    department      VARCHAR(255) NOT NULL DEFAULT '',
    description     TEXT NOT NULL DEFAULT '',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      DOUBLE PRECISION NOT NULL DEFAULT EXTRACT(EPOCH FROM NOW()),
    updated_at      DOUBLE PRECISION
);

-- ── Candidates ──────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS candidates (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(255) NOT NULL,
    email           VARCHAR(255) NOT NULL,
    position_id     INTEGER REFERENCES positions(id) ON DELETE SET NULL,
    phone           VARCHAR(50) NOT NULL DEFAULT '',
    referral_source VARCHAR(255) NOT NULL DEFAULT '',
    status          VARCHAR(50) NOT NULL DEFAULT 'received',
    stage           VARCHAR(50) NOT NULL DEFAULT 'pending',
    created_at      DOUBLE PRECISION NOT NULL DEFAULT EXTRACT(EPOCH FROM NOW()),
    updated_at      DOUBLE PRECISION
);

-- ── Notes ───────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS notes (
    id              SERIAL PRIMARY KEY,
    candidate_id    INTEGER NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    content         TEXT NOT NULL,
    author          VARCHAR(255) NOT NULL DEFAULT '',
    created_at      DOUBLE PRECISION NOT NULL DEFAULT EXTRACT(EPOCH FROM NOW())
);

-- ── Indexes ─────────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_candidates_status   ON candidates(status);
CREATE INDEX IF NOT EXISTS idx_candidates_stage    ON candidates(stage);
CREATE INDEX IF NOT EXISTS idx_candidates_email    ON candidates(email);
CREATE INDEX IF NOT EXISTS idx_notes_candidate_id  ON notes(candidate_id);
CREATE INDEX IF NOT EXISTS idx_users_email         ON users(email);