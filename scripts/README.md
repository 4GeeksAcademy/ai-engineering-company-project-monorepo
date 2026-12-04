# `scripts` folder

This folder contains **helper scripts** for the monorepo: development automation, maintenance utilities, repetitive tasks (setup, lint, migrations, data generation, etc.), and internal tooling.

- **Main purpose**: group support tools that do not belong to a specific app, agent, or pipeline but make the team’s work easier.
- **Recommendation**: document each script (what it does, parameters, requirements, usage examples) and keep them reproducible (and safe) across environments.

## Nightly telemetry export

Run `python scripts/nightly_export.py` directly. It exports the previous UTC day from `telemetry_events` to `data/raw/telemetry_YYYY-MM-DD.csv`, triggers the existing supply pipeline subprocess, and records the run in `job_runs`. Set `TARGET_DATE=YYYY-MM-DD` to test an arbitrary date. The cron entry is documented in `infra/nightly-export.crontab`.

> _Spanish version: [README.es.md](./README.es.md)._
