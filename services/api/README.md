# Brasaland Supplier Directory API

A lightweight backend for Brasaland's internal supplier directory. The API provides supplier registration, listing and filtering, rate updates with audit timestamps, and supplier status management.

## Technologies

- Python 3.11+
- FastAPI for HTTP endpoints and interactive API documentation
- Pydantic for request/response validation
- TinyDB for lightweight JSON-file storage
- uv for dependency and command management
- pytest for automated tests

Supplier records are persisted in the repository-root `data/suppliers.json` file. The database is generated and populated by the seeder; Git ignores it.

## Install dependencies

From this directory (`services/api`):

```bash
uv sync
```

This installs the project and its development dependency group, including pytest and httpx.

## Seed the supplier database

Run the manual seeder with:

```bash
uv run seed
```

Seeding also runs automatically when the API starts. Existing supplier records are left unchanged; missing seed records are inserted unless their name and country are recorded as intentionally deleted.

When the `DELETE /suppliers/{id}` endpoint removes an original seeded supplier, its name and country are saved in the separate `deleted_seed_suppliers` TinyDB table in the same `data/suppliers.json` database file. The seeder checks this table, so repeated manual seeding and server restarts do not restore intentionally deleted seed suppliers. Deleting a supplier that was not part of the original seed list does not add an exclusion.

## Start the FastAPI server

From `services/api`:

```bash
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API is then available at `http://127.0.0.1:8000`.

## Run automated tests

```bash
uv run pytest
```

## Available endpoints

| Method   | Path                     | Description                                                                       |
| -------- | ------------------------ | --------------------------------------------------------------------------------- |
| `POST`   | `/suppliers`             | Create a supplier (`201 Created`).                                                |
| `GET`    | `/suppliers`             | List suppliers; optionally filter with `country` and `category` query parameters. |
| `GET`    | `/suppliers/{id}`        | Retrieve one supplier.                                                            |
| `PATCH`  | `/suppliers/{id}/rate`   | Update a positive rate and its `updated_at` audit timestamp.                      |
| `PATCH`  | `/suppliers/{id}/status` | Activate or suspend a supplier.                                                   |
| `DELETE` | `/suppliers/{id}`        | Delete an erroneous supplier record.                                              |

Successful reads and updates return `200 OK`; missing suppliers return `404 Not Found`; invalid request data returns `422 Unprocessable Entity`.

## Swagger / OpenAPI documentation

With the server running, open the interactive Swagger UI at:

```text
http://127.0.0.1:8000/docs
```

The OpenAPI schema is available at `http://127.0.0.1:8000/openapi.json`.
