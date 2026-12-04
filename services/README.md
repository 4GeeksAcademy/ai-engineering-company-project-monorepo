# `services` folder

This folder contains **all the backend services** (APIs and background workers) related to the company for the cross-functional AI Engineering project.

Each subfolder inside `services/` must correspond to **one specific service** (for example: `admin-api`, `data-processor-worker`) and include its own technical and functional documentation.

- **Main purpose**: to centralize all the backend logic, APIs, and queue consumers that support the company's use cases.
- **Recommendation**: document in this file (or in sub-READMEs) the services you add, their objective, the technology used, and how to run them.

## Async reporting worker

The FastAPI producer and the independent Celery worker share Redis through `REDIS_URL`. In local Docker Compose, Redis uses the `redis:7-alpine` image with a persistent AOF volume and `noeviction`; Flower is exposed at `http://localhost:5555` for development monitoring.

Start the stack from the repository root with `docker compose up --build api redis worker flower`. Start the API separately with `docker compose up api`, then start/stop the worker with `docker compose up -d worker` / `docker compose stop worker`. Flower is available at `http://localhost:5555`. Queue status remains queryable using the API while the worker runs independently.

The reporting endpoint is `POST /reporting/pipeline-runs?month_start=YYYY-MM-DD`; it returns `202 Accepted` and a task ID. Poll `GET /tasks/{task_id}` for `pending`, `started`, `success`, or `failure`. Messages contain only the normalized month identifier. Tasks use bounded execution time and exponential retry; final failures are recorded in the PostgreSQL `task_dead_letters` table. Apply the additive migration only through the approved Alembic process.

Do not expose Flower publicly without authentication and network controls. Do not put patient or other sensitive payloads in queue arguments or task logs.

> _Spanish version: [README.es.md](./README.es.md)._
