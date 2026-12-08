# `infra` folder

This folder contains **infrastructure configurations** for the monorepo (for example: Dockerfiles, Terraform scripts, deployment manifests, Nginx configs, etc.).

- **Main purpose**: to centralize the definition of the infrastructure required to run the company's applications and services.
- **Recommendation**: document how to provision and deploy the infrastructure.

## Nightly telemetry export

`nightly-export.crontab` runs `scripts/nightly_export_cron.sh` at `02:00 UTC` every day (`0 2 * * *`). The launcher resolves the repository path itself and starts the standalone script outside FastAPI. Install it with `crontab infra/nightly-export.crontab` on the production host after replacing the repository path and log location, and reviewing the service user's environment.

The cron process requires `DATABASE_URL` and uses `TARGET_DATE=YYYY-MM-DD` to override the previous UTC day for testing. It never runs in the API process or imports FastAPI application code.

> _Spanish version: [README.es.md](./README.es.md)._
