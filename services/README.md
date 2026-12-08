# `services` folder

This folder contains **all the backend services** (APIs and background workers) related to the company for the cross-functional AI Engineering project.

Each subfolder inside `services/` must correspond to **one specific service** (for example: `admin-api`, `data-processor-worker`) and include its own technical and functional documentation.

- **Main purpose**: to centralize all the backend logic, APIs, and queue consumers that support the company's use cases.
- **Recommendation**: document in this file (or in sub-READMEs) the services you add, their objective, the technology used, and how to run them.

## DEV-55: Redis and Celery

`services/celery_app.py` defines the Brasaland Celery application. By default, Redis database `0` is the broker and database `1` stores task results; for other `REDIS_URL` values, the same URL is used for both. Docker Compose starts an independent worker and Flower on localhost port `5555`.

`POST /reporting/pipeline-runs` now enqueues the weekly Prefect pipeline and returns HTTP 202 with `task_id`. The optional `week_start` must be a Monday; when omitted, the previous UTC week is fixed at submission. An authenticated owner can poll `GET /tasks/{task_id}` for `task_id`, `status` and `result`. Status is the lowercase Celery state; the result is available on success or contains the error message on failure. Unknown tasks and other users' tasks return 404. Celery results expire after 24 hours, after which Celery reports `pending` even for previously completed tasks.

Before starting the services, apply `infra/migrations/20261205_async_tasks.sql` to the PostgreSQL database configured by `DATABASE_URL` (for example, using `psql` with a PostgreSQL connection URI and `-f infra/migrations/20261205_async_tasks.sql`). Configure `DATABASE_URL`, `JWT_SECRET_KEY` and, if needed, `REDIS_URL`, then run `docker compose up -d --build backend redis worker flower`. Flower is available at `http://localhost:5555`.

Celery has a `max_retries=3` ceiling, but the application stops after three consecutive failures: one initial attempt and at most two retries, with delays of 1 and 2 seconds. The third failure is written to the DLQ; the third Celery retry is deliberately not used. This satisfies the three-failure threshold and the configured ceiling, but not an interpretation requiring three retries to actually execute before the DLQ. `async_task_dead_letters` stores the task ID, final attempt, complete error message and UTC timestamp; restrict database and log access accordingly. If the database is unavailable at final failure, the worker cannot persist the dead letter and the task fails with that storage error. Worker-loss redelivery is separate from application retries and can execute a task again; it is not counted by `max_retries`.

The weekly pipeline's database upsert and per-week lock protect its reporting rows from duplicate inserts. Celery delivery is at least once, not exactly once: other side effects such as validation snapshots may be repeated after worker loss. A broker error during submission returns HTTP 503; because the database registration and broker publication cannot be atomic, an unqueued ownership record may remain, or an ambiguous publish may have reached the broker. Check the pipeline audit before resubmitting.

This changes the POST response from a completed pipeline record to HTTP 202 and a task ID. The current backoffice reporting page only reads weekly results and does not call this POST; any external consumer of the old POST response must switch to polling the task endpoint.

The telemetry Pandas report is also potentially heavy, but it should remain a smaller follow-up because the existing endpoint already has caching and can be converted after API/task result contracts are defined.

> _Spanish version: [README.es.md](./README.es.md)._
