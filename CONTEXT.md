# Brasaland Supplier Directory — Milestone 09: Lightweight Storage API

## Company and business problem

Brasaland Digital is the internal technology unit of Brasaland, a grilled-food restaurant chain with 14 locations in Colombia and Florida. Brasaland works with around 20 active suppliers across the two markets. Procurement Manager Lucía Fernández currently manages the supplier directory in a spreadsheet shared by email; multiple circulating versions make it unclear which is official. This project provides a single source of truth for supplier information, rates, and status.

## Supplier model

| Field           | Type            | Requirement / constraint                                                                                               |
| --------------- | --------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `name`          | string          | Required; supplier trade name.                                                                                         |
| `country`       | string          | Required; `Colombia` or `USA`.                                                                                         |
| `categories`    | list of strings | Required; at least one valid category; multiple categories are allowed.                                                |
| `rate_per_unit` | float           | Required; greater than 0; current rate per unit in the country currency.                                               |
| `currency`      | string          | Required; must match country: `COP` for Colombia, `USD` for USA.                                                       |
| `updated_at`    | datetime        | System-generated timestamp of the last rate update; update it to the exact timestamp whenever `rate_per_unit` changes. |
| `status`        | string          | Required; `active` or `suspended`.                                                                                     |
| `contact_email` | string          | Optional.                                                                                                              |
| `notes`         | string          | Optional; internal procurement team notes.                                                                             |

Valid categories: `carne`, `verduras_y_hortalizas`, `salsas_y_condimentos`, `bebidas`, `packaging`, `productos_limpieza`, `lacteos`, `carbon_y_combustible`.

Valid statuses: `active`, `suspended`.

Business rules: reject country/currency mismatches; every category must be valid and the list must contain at least one category. Suppliers are suspended rather than removed in normal operations; `DELETE` is for correcting erroneous data, not the usual workflow.

## Initial data and seeding

Seed exactly the 15 supplier records in the `SUPPLIERS_SEED` list in `brasaland-BRIEFING.md`; use that list as the source of truth rather than duplicating the records here. Seeding must be idempotent: rerunning it must not create duplicate suppliers. Seed automatically at API startup and provide the `uv run seed` command for manual seeding. Both seeding paths must report the number of records inserted.

## Implementation locations and stack

- Backend: `services/api`.
- Frontend: `uis/backoffice`.
- Required backend technology: FastAPI, TinyDB, Pydantic, and uv.
- Supplier endpoints belong in `services/api/routes/suppliers.py`.

## API requirements

Implement these endpoints:

- `POST /suppliers` — create a supplier.
- `GET /suppliers` — list suppliers; support `country` and `category` query parameters for filtering.
- `GET /suppliers/{id}` — retrieve one supplier.
- `PATCH /suppliers/{id}/rate` — update the rate and its `updated_at` timestamp.
- `PATCH /suppliers/{id}/status` — activate or suspend a supplier.
- `DELETE /suppliers/{id}` — remove erroneous data; successful deletion returns `200 OK`.

## Frontend requirements and HTTP statuses

The directory page must be accessible from the application menu. It must show all suppliers with a clear active/suspended indication; filter by country (Colombia / USA) and category, updating results without reloading the page; register a supplier using a form that validates required fields and displays API errors; update an existing supplier's rate; and activate or suspend a supplier with a single click. Rate and status changes must appear after successful API responses. Use the API's expected HTTP status codes: `201 Created` for successful supplier creation, `200 OK` for successful reads, updates, and deletion, `404 Not Found` when a supplier does not exist, and `422 Unprocessable Entity` for validation errors.
