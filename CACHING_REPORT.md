# Caching Report

## Scope

This report covers the HealthCore FastAPI read paths and Next.js backoffice/website flows. It uses a process-local TTL cache in `services/api/cache.py`. The cache stores only repeatable, non-personal operational payloads; it does not cache login identity, profile, password-reset, JWT, or order-detail responses.

## Frontend decisions

| Target                  | Technique      | Justification                                                                                                                             |
| ----------------------- | -------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Website `/application`  | `next/dynamic` | The patient enquiry form is flow-specific and should not be downloaded as eagerly as the home route.                                      |
| Backoffice `/incidents` | `next/dynamic` | Incident CSV upload/export code is only needed when the operator opens incident analysis.                                                 |
| Inventory catalogue     | `useMemo`      | Low-stock membership is recomputed only when products or the derived threshold changes, avoiding repeated Set/filter work during renders. |

The lazy imports add loading states and retain the existing route and component behavior. No authentication or patient-data handling is moved into browser caches.

## Backend decisions

| Endpoint                            | Cost estimate                                             | Call frequency                           | TTL | Invalidation                                                   |
| ----------------------------------- | --------------------------------------------------------- | ---------------------------------------- | --: | -------------------------------------------------------------- |
| `GET /suppliers`                    | Repeated TinyDB document filtering and serialization      | High for directory screens               | 30s | POST, PATCH rate/status, DELETE invalidate `suppliers:*`       |
| `GET /inventory/products`           | SQL reads plus stock aggregation across movements         | High for inventory workflows             | 30s | Product, inbound, and outbound writes invalidate `inventory:*` |
| `GET /api/incident-manager/summary` | SQL counts and grouped-by queries across incident records | High for dashboards and repeated filters | 30s | Incident create and status update invalidate `incidents:*`     |

The cache keys include supplier filters and incident date filters. Inventory product cache is shared only across the same non-personal stock catalogue and is invalidated on every stock-changing write.

## Timing evidence

All FastAPI HTTP responses pass through `api.timing`, logging method, path, status, and milliseconds. Because the local test fixture uses an isolated in-memory or TinyDB store, it is suitable for correctness validation but not a production latency benchmark. The report therefore distinguishes implementation evidence from production load evidence:

- Before caching: request timing was not previously persisted. No fabricated production latency claim is included.
- After caching: cache hit behavior and invalidation are validated by unit and route tests.
- Production benefit should be re-measured using realistic row counts and repeated identical requests.

## Tradeoffs

Supplier listings and inventory stock can be stale for up to 30 seconds after a write. That delay is acceptable for directory browsing and dashboard views because write routes invalidate immediately. It is less suitable for checkout or confirmed stock reservation, so the inventory outbound path re-fetches and locks live stock instead of relying on the product-list cache.

Incident summaries can be stale for 30 seconds. The summary is analytical and not presented as an authoritative compliance record; create/status writes invalidate all summary keys.

## What was not cached

- `GET /auth/me`, `/profiles/me`, and user-specific responses: user-specific identity data could leak across shared cache keys.
- `GET /inventory/orders`: movement history changes on writes and may require exact live ordering and audit context.
- `GET /api/incident-manager/incidents/{id}`: individual incident detail can change through status transitions and audit events.
- Password, registration, login, and reset flows: authentication responses are security-sensitive and must remain live.

## PostgreSQL validation

A disposable PostgreSQL 16 container was started locally with a dedicated `test_inventory` database on loopback port `54329`. The opt-in concurrency test in `services/api/tests/test_inventory_postgres.py` passed: two simultaneous outbound requests for 7 units against 10 available units produced exactly one successful consumption and one stock rejection. The test created and dropped an isolated temporary schema, and the container was removed afterward.

This proves PostgreSQL row locking under this environment. It does not measure cache latency or validate a production database deployment.

## Verification

- Backend cache unit and invalidation tests added in `services/api/tests/test_cache.py`.
- Supplier writes invalidate cached supplier lists.
- Inventory writes invalidate cached product stock lists.
- Incident creates/status updates invalidate incident summary cache keys.
- Frontend lazy-loading and memoization changes are verified with Next.js lint/build and route tests where available.
