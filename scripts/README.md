# `scripts` folder

This folder contains **helper scripts** for the monorepo: development automation, maintenance utilities, repetitive tasks (setup, lint, migrations, data generation, etc.), and internal tooling.

- **Main purpose**: group support tools that do not belong to a specific app, agent, or pipeline but make the team’s work easier.
- **Recommendation**: document each script (what it does, parameters, requirements, usage examples) and keep them reproducible (and safe) across environments.

> _Spanish version: [README.es.md](./README.es.md)._

## Nightly telemetry export (DEV-53)

`scripts/nightly_export.py` is an independent background process, not a FastAPI endpoint.
It exports the previous UTC day of `telemetry_events` to `data/raw/telemetry_YYYY-MM-DD.csv`,
claims the job atomically in `job_runs`, and then executes the existing weekly pipeline as a subprocess.

Run manually:

```bash
TARGET_DATE=2026-12-04 python scripts/nightly_export.py
```

Without `TARGET_DATE`, it processes yesterday in UTC. `TARGET_DATE` must use `YYYY-MM-DD`.
The UTC cron entry is `0 2 * * *` and runs every day at 02:00.
