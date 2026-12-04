# HealthCore Talent Pipeline Tracker — API

Central backend service for the HealthCore Talent Pipeline Tracker, built following the architecture in [`/services/architecture.md`](../architecture.md).

## Architecture

**Pattern:** Layered FastAPI (API → Service → Repository)

```
src/
├── app.py              # Application factory, middleware, exception handlers
├── candidates/         # Candidate records domain
│   ├── router.py       #   API layer — HTTP routes and serialisation
│   ├── service.py      #   Service layer — business logic, transition validation
│   ├── repository.py   #   Repository layer — data access
│   └── schemas.py      #   Pydantic request/response models
├── notes/              # Interview notes domain
│   ├── router.py
│   ├── service.py
│   ├── repository.py
│   └── schemas.py
├── recruitment/        # Shared recruitment domain
│   └── models.py       #   Enums, status/stage labels, transition rules
└── common/             # Cross-cutting concerns
    ├── database.py     #   Thread-safe in-memory store (swappable for PostgreSQL)
    └── exceptions.py   #   Domain-specific exceptions
```

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Start the dev server
uvicorn src.app:app --reload --port 8000
```

The API documentation is then available at:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

### Candidates

| Method | Path               | Description              |
| ------ | ------------------ | ------------------------ |
| GET    | `/candidates`      | List / search candidates |
| POST   | `/candidates`      | Create a candidate       |
| GET    | `/candidates/{id}` | Candidate detail         |
| PUT    | `/candidates/{id}` | Full candidate update    |
| PATCH  | `/candidates/{id}` | Partial candidate update |
| DELETE | `/candidates/{id}` | Delete a candidate       |

### Notes

| Method | Path                     | Description              |
| ------ | ------------------------ | ------------------------ |
| GET    | `/candidates/{id}/notes` | List notes for candidate |
| POST   | `/candidates/{id}/notes` | Add a note               |
| DELETE | `/notes/{noteId}`        | Remove a note            |

### System

| Method | Path      | Description  |
| ------ | --------- | ------------ |
| GET    | `/health` | Health check |

## Domain Model

### Candidate Status (machine → human)

| API Value     | UI Label    |
| ------------- | ----------- |
| `received`    | Received    |
| `in_progress` | In progress |
| `selected`    | Selected    |
| `discarded`   | Discarded   |

### Candidate Stage (machine → human)

| API Value             | UI Label            |
| --------------------- | ------------------- |
| `pending`             | Pending review      |
| `review`              | Under review        |
| `personal_interview`  | Personal interview  |
| `technical_interview` | Technical interview |
| `offer_presented`     | Offer presented     |

> Raw API values (`in_progress`, `personal_interview`) must never be displayed to end users. The UI should use the label maps from `src/recruitment/models.py`.

## Design Decisions

1. **Thread-safe in-memory store** — Uses `InMemoryDB` backed by `threading.Lock` to prevent concurrent-update corruption (the exact problem Diane Foster reported with the shared spreadsheet).
2. **Validated status/stage transitions** — The service layer enforces allowed transitions (e.g. `discarded` is terminal; `pending` can advance to `review` or `personal_interview` but not to `offer_presented` directly).
3. **Consistent error responses** — All errors return `{"error": "...", "message": "...", "detail": {...}}` — no silent failures.
4. **Domain-based modules** — Organised by recruiting domain (`candidates/`, `notes/`, `recruitment/`, future `users/`) rather than by technical layer, enabling independent evolution.
5. **Future-proof** — The repository abstraction makes it straightforward to swap `InMemoryDB` for PostgreSQL without touching business logic.
