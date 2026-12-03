# TrackFlow Supplier Directory API

Use Python 3.11 or later and [uv](https://docs.astral.sh/uv/getting-started/installation/).
From the monorepo root, run:

```sh
cd services/api
uv sync --locked
uv run seed
uv run uvicorn main:app --host 127.0.0.1 --port 8767
```

Open [Backoffice](http://127.0.0.1:8767/backoffice/) or [Swagger UI](http://127.0.0.1:8767/docs).
The application seeds the initial 15 [TrackFlow briefing records](https://github.com/4GeeksAcademy/ai-engineering-syllabus/blob/main/content/contexts/supplier-directory/CONTEXT-trackflow.en.md) automatically, so the explicit seed command is optional. It reports how many records were inserted and subsequent runs preserve edits and deletions. The default file is `.data/suppliers.json` relative to the API directory. Set `SUPPLIER_DB_PATH` to use a separate file. Run one API worker per file and stop it before running the seed command on that same file.

| Method and path | Behavior |
| --- | --- |
| `POST /suppliers` | Register a supplier and return its ID with the complete record |
| `GET /suppliers` | List suppliers, optionally using `country`, `category`, or both |
| `GET /suppliers/{id}` | Read one supplier by TinyDB ID |
| `PATCH /suppliers/{id}/rate` | Set `rate_per_shipment` and update its UTC timestamp |
| `PATCH /suppliers/{id}/status` | Set `status` to `active` or `suspended` |
| `DELETE /suppliers/{id}` | Remove a supplier and return its ID |

Example query:

```sh
curl 'http://127.0.0.1:8767/suppliers?country=Spain&category=carrier_last_mile'
```

Run the API and persistence tests from `services/api`:

```sh
uv run --locked python -m unittest discover -s tests -v
```
