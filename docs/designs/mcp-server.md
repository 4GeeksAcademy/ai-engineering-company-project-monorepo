# MCP server for the Incidents & Inventory tools, and the LangGraph migration

Status: design only (Elephant phase of Elephant–Goldfish) — nothing in this
document has been implemented. No code under `mcps/` or
`services/api/app/services/rag_agent/` has been changed to produce this
spec; every claim about current behavior below was verified by reading the
cited file as it exists today.

Companion docs: [`mcps/README.md`](../../mcps/README.md) (the convention
this new server must follow), [`services/api/app/services/rag_agent/README.md`](../../services/api/app/services/rag_agent/README.md)
(the agent this migration changes).

---

## 0. Current state (grounded in the repository)

### 0.1 Incidents Manager

- Service: `services/api/app/services/incidents.py` — `create_incident`,
  `get_incident_by_id`, `list_incidents`, `update_incident`,
  `update_incident_status`, `get_incident_metrics`. Backed by
  `incidents_table` (`app/models/incident_storage.py`), a plain `text`
  primary key (`id`) — **not** a `uuid` column, because
  `create_incident()` mints a real `uuid4()` string
  (`services/incidents.py:380`) while the CSV importer
  (`seed_incidents.py`) reuses the legacy report's own code
  (e.g. `BRS-000001`) as the row id. Both are valid primary keys in the
  same table (`incident_storage.py`'s own module docstring).
- Router: `services/api/app/routers/incidents.py`, mounted at
  `settings.API_V1_PREFIX` = `/api/v1` (`app/core/config.py:21`,
  `app/main.py:107`). So the real paths are:
  - `POST /api/v1/incidents` — create (`IncidentCreate`)
  - `GET /api/v1/incidents` — list/filter (`status`, `category`, `branch`,
    `origin`, `search`, `page`, `limit`)
  - `GET /api/v1/incidents/{id}` — get one
  - `PATCH /api/v1/incidents/{id}` — edit fields (`IncidentUpdate` —
    `title`, `description`, `category`, `branch`, `customer_id`,
    `reporter_id`; **no `status` field at all**, so this endpoint already
    cannot change lifecycle state)
  - `PATCH /api/v1/incidents/{id}/status` — lifecycle transition
    (`IncidentStatusUpdate` — `status`, optional `satisfaction_score`)
  - This is the real path the user's brief shortens to
    `/api/incidents/{id}/status`; the `/v1` segment is required.
- Schemas (`app/models/schemas.py:63–139`): `IncidentOrigin` =
  `customer|branch|headquarters`; `IncidentStatus` =
  `open|in_progress|resolved|discarded`; `IncidentCategory` = Literal
  `CUSTOMER_COMPLAINT|EQUIPMENT|SUPPLY|FOOD_QUALITY|STAFF`; legal
  transitions (`INCIDENT_STATUS_TRANSITIONS`, `schemas.py:81–86`):
  `open → {in_progress, discarded}`, `in_progress → {resolved,
  discarded}`, `resolved`/`discarded` are terminal. Resolving requires a
  `satisfaction_score` (1–5) already on file or supplied in the same
  call (`IncidentFields.resolved_incidents_require_score`,
  `services/incidents.py:479–480`). An illegal transition raises
  `ValueError` → the router turns it into `400`
  (`routers/incidents.py:274–277`).
- Auth today: `get_current_user`/`require_any_user` on every one of
  these routes (`app/core/deps.py`) — **no per-ticket ownership or
  tenant check exists**; `customer_id`/`reporter_id` are free-text legacy
  codes, not foreign keys (`incident_storage.py`'s own docstring,
  confirmed again by `tools/incident_ticket.py:20–34`, written in the
  prior phase of this same agent work).

### 0.2 Inventory Manager

- Router: `services/api/app/routers/inventory.py`, same `/api/v1`
  prefix → `GET /api/v1/inventory/products`,
  `GET /api/v1/inventory/products/{id}`,
  `PATCH /api/v1/inventory/products/{id}` (staff only — `minimum_stock`
  only), `POST /api/v1/inventory/orders/inbound`,
  `POST /api/v1/inventory/orders/outbound` (both `require_any_user`).
  **Re-verified in the third pass (2026-12-11):** `list_products`
  (`inventory.py:128–135`) takes **no query parameters whatsoever** —
  only `db`/`current_user` — and unconditionally returns
  `[to_product_response(db, item) for item in db.exec(select(MenuItem)).all()]`,
  i.e. every product in the table, every time. There is no `sku`,
  `name`, `category`, `country`, or `city` filter on this endpoint
  today. §1.6 below was rewritten specifically because of this; do not
  design any tool around filtered-list query params until that
  endpoint itself is changed (not in scope here).
- Public helpers already extracted for reuse (`inventory.py:47–82`):
  `current_stock(db, ingredient_id, country, city)` —
  `sum(InboundStock.quantity) - sum(StockExit.quantity)`, scoped to
  country+city — and `to_product_response(db, item) -> MenuItemResponse`.
  Both are used by `GET /inventory/products*` **and** by the existing
  in-process tool (`tools/inventory.py:42`) — this spec reuses the same
  two functions again, never a third re-implementation of the stock
  formula.
- `ProductCategory` (`schemas.py:227–229`) = Literal `Meat|Produce|
  Beverages|Dairy|Seafood|Spices|Other`. Real seeded SKUs look like
  `BRS-MED-001` (`seed_inventory.py:24–29` — `Churrasco Brasaland
  Medellín`, `country="Colombia"`, `city="Medellín"`). **Re-verified in
  the third pass:** the seed does set a category explicitly —
  `category="Meat"` (`seed_inventory.py:61`), not `Other` as an earlier
  draft of this document claimed; `Other` is only the schema's
  fallback for products the seed never touches.
- Auth: reads (`GET /products*`) only need `require_any_user`; writes
  (create product, `PATCH minimum_stock`, both order endpoints) need
  `require_staff` or `require_any_user` depending on the route — see
  `inventory.py:111–254`. The read tool this spec adds only ever needs
  `require_any_user`-equivalent privilege.

### 0.3 The existing in-process client this migration replaces

Built in the immediately preceding phase of this same agent work:

- `services/api/app/services/rag_agent/tools/incident_ticket.py` —
  `TicketQueryArgs` (`ticket_id` or any of `status/category/branch/
  origin/search`, at-least-one-criterion validator), `query_ticket()`
  calling `get_incident_by_id`/`list_incidents` **directly, in the same
  Python process** (module docstring, lines 1–35: explicitly chosen
  over HTTP because "the Incident Manager lives in this same
  `services/api` package"). Only imports the two read functions — never
  `create_incident`/`update_incident`/`update_incident_status`.
- `services/api/app/services/rag_agent/tools/inventory.py` — same
  pattern, `InventoryQueryArgs`, `query_inventory()`, imports
  `current_stock`/`to_product_response` directly.
- `tools/contracts.py` — shared `ToolOutcome` enum
  (`found|not_found|timeout|error|access_denied`),
  `DEFAULT_TOOL_TIMEOUT_SECONDS = 5.0`, `run_with_timeout()` (a
  `ThreadPoolExecutor` + `future.result(timeout=...)`, documented as
  *not* actually cancelling a hung call), `json_safe()`.
- `services/api/app/services/rag_agent/question_router.py:classify()` —
  deterministic regex/keyword router returning a `RouteDecision(route,
  tool_name, tool_args)` where `tool_name` is
  `Literal["incident_ticket", "inventory"]` and `tool_args` is the
  already-validated `TicketQueryArgs`/`InventoryQueryArgs`
  `.model_dump()`.
- `graph.py:query_tool_node` (lines 115–141) is the single call site:
  it reads `state["tool_name"]`, re-validates `state["tool_args"]`
  against the matching pydantic model, calls `query_ticket()` /
  `query_inventory()`, and stores the JSON-safe result dict (`outcome`,
  `ticket`/`product`, `matches`, `error_message`) into
  `state["tool_result"]`. This is **"el cliente directo que usa
  LangGraph"** the brief asks to replace, and `query_tool_node` is the
  one node this migration's section 4 rewires.
- `compose.py` reads `state["tool_result"]["outcome"]`/`["ticket"]`/
  `["product"]`/`["matches"]` by exactly those dict keys — this is the
  seam the MCP migration must preserve byte-for-byte to avoid rewriting
  `compose.py` as well (see §4.1).

### 0.4 Existing authentication — not OAuth

- `app/core/security.py` — home-grown HS256 JWT. `create_access_token`
  signs `{"sub": <user id>, "role": <str>, "exp": ...}` with
  `settings.SECRET_KEY`; `decode_access_token` just verifies the
  signature/expiry. No issuer, audience, scope, or JWKS — this is not
  OIDC-compatible and was never meant to be.
- `app/core/deps.py` — `get_current_user` decodes that JWT and loads the
  user from `app.services.users`; `require_roles(*roles)` builds
  `require_staff` (`admin`/`manager`, `app/models/user.py:25`) and
  `require_admin`. `require_any_user` is just "any authenticated,
  active user."
- **There is no OAuth 2.1/OIDC provider anywhere in this repository
  today.** Section 2 below has to introduce one; see open decision
  O-1.

### 0.5 `mcps/` and dependency-management conventions

- `mcps/README.md` (already present, pre-dates this spec): *"Each
  subfolder inside `mcps/` must correspond to **one specific MCP
  server** ... and include its own documentation."* `mcps/` is
  currently empty of servers (only the two README files exist).
- Python dependency management in this monorepo is per-package, `uv`-
  style `pyproject.toml` (`services/api/pyproject.toml`;
  `data/pipelines/knowledge-base-rag/pyproject.toml` is the closest
  sibling precedent — a small, independent package with its own
  `[project.dependencies]` and a `dev` group, not folded into
  `services/api`). The new MCP server follows that same pattern: its
  own `mcps/incidents-inventory-mcp/pyproject.toml`, not an addition to
  `services/api/pyproject.toml`.
- `docker-compose.yml` already runs several independent local services
  (`redis`, `qdrant`, `flower`) bound to `127.0.0.1` with no auth of
  their own, each with its own `networks: [brasaland-net]` entry — the
  template this spec's new `mcp-incidents-inventory` (and, if needed,
  `keycloak`) services follow in local dev.

---

## 1. MCP server and tools

### 1.1 Package layout

```
mcps/incidents-inventory-mcp/
├── README.md                 # tool catalogue, scopes, local run instructions
├── pyproject.toml            # own uv project — fastmcp, mcpauth, httpx
├── .env.example
├── server.py                 # FastMCP app + mcpauth resource-server mount
├── auth.py                   # mcpauth config: issuer, PRM, scope map
├── backend_client.py         # httpx client calling the REAL /api/v1 REST endpoints,
│                              # with the 5s timeout (contracts.py's pattern, reused)
├── tools/
│   ├── __init__.py
│   ├── incidents.py           # create_incident, update_incident_fields,
│   │                           # update_incident_status, query_incident
│   └── inventory.py           # list_inventory_products (no filters, §1.6)
├── observability.py          # per-invocation logging (see §2.5)
└── tests/
    ├── test_tools_unit.py     # backend_client mocked
    └── test_tools_integration.py  # requires a live backend; skipped by default
```

Transport decision (new, distinct from §0.3): the MCP server talks to
the backend over **real HTTP**, against the already-deployed
`/api/v1/...` REST endpoints — not an in-process import of
`app.services.incidents`/`app.routers.inventory`. Unlike the agent's
existing tools, this server is a separately deployable process (meant
to run in GitHub Codespaces and be reachable by MCP Playground and any
other remote MCP client, §3), so there is no shared Python process to
import into, and the brief's own wording ("endpoint real",
`PATCH /api/incidents/{id}/status`) names an HTTP endpoint, not a
function. `backend_client.py` wraps `httpx.AsyncClient`, applies the
same 5-second default timeout as `tools/contracts.py`
(`MCP_TOOL_TIMEOUT_SECONDS`, defaulting to `5`, mirroring
`AGENT_TOOL_TIMEOUT_SECONDS`'s existing convention in `.env.example`),
and never retries — one request, one explicit outcome.

How the MCP server authenticates *to* the backend: a dedicated backend
service account (created once, e.g. via a `seed-mcp-service-account`
script analogous to `seed_users.py`), role `user` (every endpoint this
server calls only needs `require_any_user`). `backend_client.py` logs
in once via `POST /api/v1/auth/login` with that account's credentials
(`MCP_BACKEND_SERVICE_EMAIL`/`MCP_BACKEND_SERVICE_PASSWORD`, never
logged), caches the resulting HS256 JWT, and refreshes it before
`ACCESS_TOKEN_EXPIRE_MINUTES` (default 30, `config.py:28`) elapses.
This internal token is never returned to, or visible from, any MCP
client — it is purely how the MCP server, as one more authenticated
backend caller, reaches the same REST endpoints a human user already
calls today.

Every tool's **output schema reuses the existing `ToolOutcome`
vocabulary verbatim** (`found|not_found|timeout|error|access_denied`)
so `compose.py` (see §0.3) does not need to change at all once the
migration lands — only where that dict comes from changes.

### 1.2 Tool: `create_incident`

| | |
|---|---|
| Name | `create_incident` |
| Description | "Log a new incident in the Incident Manager. Always created with status `open` — use `update_incident_status` for every later lifecycle change." |
| Backing endpoint | `POST /api/v1/incidents` |
| Scope | `incidents:write` |

**Settled in the fourth pass (O-2 closed):** `IncidentCreate` (re-read
`services/api/app/models/schemas.py:89–113`) is `IncidentFields` —
`title` (required), `description` (required), `category` (required),
**`status: IncidentStatus = IncidentStatus.OPEN`** (has a default, is
not required), `origin` (required), `branch` (required), `customer_id`
(optional, `^CLI-\d{6}$`), **`satisfaction_score`** (optional, 1–5 —
missing from every earlier draft of this input schema; added below),
`reporter_id` (optional, `^MGR-\d{2}$`), `incident_date` (optional). So
`status` is a real, settable field of the REST contract today (the
REST endpoint itself does not stop a caller from creating an incident
already `resolved`) — the user's decision for this tool is to still
expose every other business field exactly as the real contract allows,
but to **not** expose `status` at all, reserving every status change
for `update_incident_status`/`PATCH /api/v1/incidents/{id}/status`.
This is a deliberate narrowing of the tool's own input schema, not a
change to the REST endpoint, and is why `create_incident()`
unconditionally receives `status=IncidentStatus.OPEN` server-side in
`tools/incidents.py`, never a caller-supplied value.

Input schema (every other real field of `IncidentCreate`, `status`
excluded):

```jsonc
{
  "title": "string, min length 1",
  "description": "string, min length 5",
  "category": "CUSTOMER_COMPLAINT | EQUIPMENT | SUPPLY | FOOD_QUALITY | STAFF",
  "origin": "customer | branch | headquarters",
  "branch": "string, min length 1",            // e.g. "COL-03", "FLA-01"
  "customer_id": "string matching ^CLI-\\d{6}$ | null",
  "satisfaction_score": "integer 1-5 | null",   // real IncidentFields field; see note below
  "reporter_id": "string matching ^MGR-\\d{2}$ | null",
  "incident_date": "ISO date | null"
}
```

**Flagged contradiction (fourth pass):** every earlier draft of this
tool's input schema omitted `satisfaction_score` entirely, even though
it is a real, always-present field of `IncidentFields`/`IncidentCreate`
— not something this tool invents. It is restored here for fidelity to
the real contract, even though it has no practical effect at creation
time: `IncidentFields.resolved_incidents_require_score`
(`schemas.py:105–109`) only *requires* it when `status is RESOLVED`,
and this tool always creates with `status=open`. A caller may still
legitimately supply it (e.g. recording a same-day customer rating
alongside the report, to be read later once the incident is resolved)
— this tool does not reject it, it just never acts on it at creation.

Example (real domain shape):

```json
{
  "title": "Walk-in fridge stopped cooling overnight",
  "description": "Compressor failure reported by closing staff",
  "category": "EQUIPMENT",
  "origin": "branch",
  "branch": "COL-03",
  "reporter_id": "MGR-07"
}
```

Output schema:

```jsonc
{
  "outcome": "found",                 // create either succeeds (found) or errors — never not_found/access_denied
  "incident": { /* IncidentResponse shape: id (uuid4), title, description,
                   category, status: "open", origin, branch, customer_id,
                   satisfaction_score: null, reporter_id, incident_date,
                   created_at, updated_at */ },
  "error_message": null
}
```

Errors: invalid category/origin/branch → MCP tool error (`isError:
true`, pydantic validation message) before any HTTP call is made;
backend unreachable/5xx/timeout → `{"outcome": "error", "incident":
null, "error_message": "The incidents service could not be reached
right now"}`, same wording convention as `tools/incident_ticket.py:131–134`.

### 1.3 Tool: `update_incident_fields`

| | |
|---|---|
| Name | `update_incident_fields` |
| Description | "Edit an incident's title/description/category/branch/customer_id/reporter_id. Never changes `status` — this tool's input schema has no status field at all; use `update_incident_status`." |
| Backing endpoint | `PATCH /api/v1/incidents/{id}` |
| Scope | `incidents:write` |

Input schema mirrors `IncidentUpdate` exactly (`title`, `description`,
`category`, `branch`, `customer_id`, `reporter_id`, all optional,
`extra="forbid"`) plus the path parameter `incident_id`. Because
`IncidentUpdate` (`schemas.py:116–124`) genuinely has no `status`
field, this separation is already enforced by the schema this tool
reuses — not something invented for MCP.

Output schema: same `{"outcome", "incident", "error_message"}` shape as
§1.2; `outcome="not_found"` when `incident_id` doesn't exist
(backend returns `404`).

### 1.4 Tool: `update_incident_status`

| | |
|---|---|
| Name | `update_incident_status` |
| Description | "Transition an incident's lifecycle status. The ONLY tool that can change status. Legal transitions: open → in_progress or discarded; in_progress → resolved or discarded. Resolving requires a satisfaction_score (1–5), supplied here or already on file." |
| Backing endpoint | `PATCH /api/v1/incidents/{id}/status` |
| Scope | `incidents:status` |

Input schema (mirrors `IncidentStatusUpdate` plus `incident_id`):

```jsonc
{
  "incident_id": "string (uuid4 or BRS-XXXXXX)",
  "status": "open | in_progress | resolved | discarded",
  "satisfaction_score": "integer 1-5 | null"
}
```

Example: `{"incident_id": "67982737-c496-4cc3-8a79-4106458458ad",
"status": "in_progress"}` — a real captured ticket id from
`tests/pipelines/fixtures/rag_agent_traces/tool_question.json`.

Output: `{"outcome", "incident", "error_message"}`. An illegal
transition (e.g. `open → resolved` directly) is **not** silently
coerced or retried — the backend's `ValueError` (400) is surfaced as a
distinct MCP tool error, with the exact backend message ("Cannot
transition incident from open to resolved"), never disguised as
`not_found` or `error`.

### 1.5 Tool: `query_incident` (read)

| | |
|---|---|
| Name | `query_incident` |
| Description | "Look up one incident by id, or search by status/category/branch/origin/free text. Read-only." |
| Backing endpoints | `GET /api/v1/incidents/{id}` (when `ticket_id` given) or `GET /api/v1/incidents` (otherwise) |
| Scope | `incidents:read` |

Input schema — identical field set to the existing, already-tested
`TicketQueryArgs` (`tools/incident_ticket.py:54–81`): `ticket_id`,
`status`, `category`, `branch`, `origin`, `search`; at-least-one-
criterion required. Reusing this exact contract (rather than inventing
a new one) is what lets §4's migration swap the transport without
touching `question_router.py`'s `tool_args` construction.

Output: `{"outcome", "ticket": {...} | null, "matches": [...] | null,
"error_message"}` — the literal JSON shape `json_safe(TicketQueryResult)`
already produces today.

### 1.6 Tool: `list_inventory_products` (read-only, write-rejecting)

**Revised in the third pass** (Goldfish Finding 1): the original draft
gave this tool `product_id`/`sku`/`name`/`category`/`country`/`city`
filter arguments mirroring the in-process `InventoryQueryArgs`. §0.2
re-confirms that the real backing endpoint, `GET
/api/v1/inventory/products`, accepts **no query parameters at all** —
it always returns the full product list. Shipping a tool that *looks*
filterable but silently ignores every filter (because the HTTP call
behind it has nowhere to put them) would be exactly the kind of
silent-wrong-answer failure the rest of this spec is designed to
avoid. First version, therefore: a plain, argument-free listing tool.
Per-field filtering is out of scope until the REST endpoint itself
gains query parameters — not something this MCP server can safely
fake client-side within this pass (fetching the whole catalogue and
filtering locally was considered and rejected for v1: it would need
its own pagination-vs-truthfulness story that §0.2 does not currently
support either, since `list_products` has no pagination).

| | |
|---|---|
| Name | `list_inventory_products` |
| Description | "List every product in the Inventory Manager, each with its computed current stock. Read-only, and takes no arguments — this tool has no fields for registering a delivery, a withdrawal, or any stock change, and no filter arguments (the backing endpoint doesn't support any yet)." |
| Backing endpoint | `GET /api/v1/inventory/products` |
| Scope | `inventory:read` |

Input schema — intentionally empty:

```jsonc
{
  "type": "object",
  "properties": {},
  "additionalProperties": false   // pydantic model_config = ConfigDict(extra="forbid")
}
```

**How a write request is rejected, concretely:** the schema declares
zero properties, so there is no `quantity`, `unit_cost`, `reason`, or
any other mutating field for a caller to target even by accident.
Combined with `extra="forbid"`, any non-empty payload — e.g.
`{"quantity": 10}`, or even `{"sku": "BRS-MED-001"}` now that filtering
isn't offered — fails pydantic validation **before the tool body
runs**. The error observable by the calling MCP client is a `tools/call`
result with `isError: true` and content:

```json
{
  "isError": true,
  "content": [{
    "type": "text",
    "text": "list_inventory_products() takes no arguments — got unexpected field(s): quantity. This tool is read-only and only lists products; it never registers stock changes."
  }]
}
```

This is stronger than a runtime "if write intent detected, reject"
branch, which could have bugs; here there is structurally no code path
from tool input to a write call, because the input has no fields to
carry write intent through in the first place.

Output schema:

```jsonc
{
  "outcome": "found" | "error" | "timeout",   // never not_found: an empty catalogue is still "found", just with products: []
  "products": [ /* MenuItemResponse shape, one per row: id, sku, name,
                   category, country, city, minimum_stock,
                   current_stock, ... */ ],
  "error_message": null
}
```

Example (real seeded row, confirmed in §0.2): a successful call
returns a `products` array that includes
`{"sku": "BRS-MED-001", "name": "Churrasco Brasaland Medellín",
"category": "Meat", "country": "Colombia", "city": "Medellín", ...}`.

**Two separate acceptance cases** (replacing the single §3.4 test #6
from the earlier draft — see the updated matrix in §3.4):

1. **Valid listing** — call `list_inventory_products` with `{}` (no
   arguments). Expected: `outcome: "found"`, `products` is a non-empty
   array, and it contains the `BRS-MED-001` row above with
   `category: "Meat"`.
2. **Write-argument attempt** — call `list_inventory_products` with
   `{"quantity": 5}`. Expected: `isError: true` with the exact content
   shape above, and — per the updated evidence requirement, §2.6 below
   — the automated test proves the backend was never called at all,
   not merely that the MCP client received an error.

**How "no write call ever reaches the inventory service" is verified**
now that the tool takes no arguments at all: see §2.6 (new) for the
concrete spy/mock-based test. The static-import guarantee from the
earlier draft still also holds and is kept as a second, independent
check: `tools/inventory.py` in this new package imports only
`backend_client.list_inventory_products` — it has no reference to
`backend_client.create_inbound_order`/`create_outbound_order`, which
don't exist in this module's namespace at all. A unit test
(`test_tools_unit.py`) asserts, via `ast`-parsing `tools/inventory.py`'s
import list, that no name resolving to an inbound/outbound/write
endpoint is imported — the same "can't call what you never imported"
guarantee `tools/incident_ticket.py:14–18` already documents for
`create_incident`/`update_incident`/`update_incident_status`.

---

## 2. OAuth and traceability

### 2.1 mcpauth as resource server

The MCP server mounts **mcpauth** in resource-server mode: it exposes
`/.well-known/oauth-protected-resource` (RFC 9728 Protected Resource
Metadata, naming this resource's identifier and the authorization
server(s) that can issue tokens for it), and validates every inbound
bearer JWT's signature, issuer, audience, and expiry against that
authorization server's JWKS — **not** FastMCP's own built-in
bearer-token auth, which is explicitly excluded per the brief (it has
no PRM support and no scope model of its own). Both `tools/list` and
`tools/call` sit behind this same resource-server middleware — an
unauthenticated or invalid-token request never reaches either JSON-RPC
method; see §2.4.

### 2.2 Scopes and least privilege

| Scope | Granted to tool(s) |
|---|---|
| `incidents:read` | `query_incident` |
| `incidents:write` | `create_incident`, `update_incident_fields` |
| `incidents:status` | `update_incident_status` |
| `inventory:read` | `list_inventory_products` |

Each tool declares its own `required_scopes` to mcpauth — a token
carrying only `incidents:read` can list every tool (tool discovery
itself is not scope-gated, so an external agent can see what exists
and what it would need) but `tools/call` for `update_incident_status`
with that token is rejected before `update_incident_status`'s body
ever runs (§2.4).

### 2.3 How the access token reaches the LangGraph agent

Two distinct tokens are involved, and they must not be confused:

1. **Backend-internal HS256 JWT** (existing scheme, §0.4) — how the MCP
   server itself authenticates to `services/api`'s REST endpoints.
   Never leaves the MCP server process (§1.1).
2. **OAuth access token** — how a caller (the LangGraph agent, MCP
   Playground, or any other MCP client) authenticates to *this* new
   MCP server. The LangGraph agent process is registered as a
   confidential OAuth client with the chosen authorization server and
   acquires its own token via the `client_credentials` grant, scoped to
   exactly the four scopes in §2.2. A small cache/refresh helper (same
   refresh-before-expiry shape as §1.1's backend login) keeps a valid
   token available; `langchain-mcp-adapters`' HTTP transport is
   configured with this token as its `Authorization: Bearer` header on
   every `tools/call`.

**Settled in the fourth pass (O-3 closed for the first version):**
this is one shared `client_credentials` token for the whole agent
service, not a per-end-user token. The end user's own identity and
role (from the existing HS256 JWT that authenticated their
`POST /api/v1/agent/query` call, `routers/agent.py:34`) does **not**
propagate into the MCP call under this design — the MCP layer only
ever sees "the LangGraph agent service" as the caller, for the first
version. Today's in-process tools have the same property (no per-user
filtering exists either, §0.1/§0.2), so this is not a regression.

**Explicitly left open, per the user's own instruction:** a future
design where tool permissions actually depend on the end user (not
just the agent service) needs token exchange (RFC 8693) to carry the
end user's existing HS256-JWT identity into an OAuth claim, plus a
real authorization model on the Incident/Inventory Manager side keyed
to that identity — neither exists today (§0.1/§0.2 confirm there is no
per-ticket/per-product ownership check at all), so there is nothing in
the current backend for a per-end-user OAuth scope to even restrict
against yet. This identity question is deliberately **not resolved**
by this spec and is carried forward as its own item, separate from the
now-closed "which token shape ships in v1" question above.

**Flagged contradiction (fourth pass, O-3/O-7's "who gets attributed"
assumption):** the fourth-pass instruction expects "the backend will
record actions under the service account" as a traceability guarantee.
Re-reading `services/api/app/services/incidents.py` (`create_incident`,
`update_incident`, `update_incident_status`, lines 377/444/461) shows
none of these three functions takes a `current_user`/actor parameter
at all, and neither `IncidentFields` nor `incident_storage.py`'s table
has any `created_by`/`actor_id`/`last_modified_by` column — confirmed
again against the full field list in §1.2 above. The router
(`routers/incidents.py`) resolves `current_user` only to satisfy
`get_current_user`/`require_any_user` as an auth **gate**; it is never
passed into the service layer or persisted. So "the backend will
register the action under the service account" is **not yet true
today for any caller**, human or machine — it is a property this
backend does not currently have for incidents at all, not something
MCP would turn off. This spec does not change backend persistence
(out of scope, §0.1), so the only attribution that is actually real
once this ships is layer 2 below. This is called out here rather than
silently assumed, per the user's explicit request to flag any
contradiction with the real code.

Given that, the two-layer attribution this design can actually
deliver, worked through one example (`create_incident` called via MCP
for the walk-in-fridge incident, §1.2's example payload):

| Layer | What is recorded | Where | Identity shown |
|---|---|---|---|
| MCP server's own audit log (§2.5) | the `tools/call` invocation | `data/process/mcp-incidents-inventory/invocations.sqlite` | the **OAuth client/subject** that called the tool — e.g. `client_id: "langgraph-agent"` (or whichever end-user subject a future token-exchange design might carry, per the open identity question above) |
| Backend's own persisted incident row | the incident itself, once created | `incidents` table, via `IncidentResponse` | **no actor at all** — only business fields (`reporter_id`, `customer_id`, etc., all free-text, §0.1); the row looks identical whether a human used the web app or the MCP server created it on the agent's behalf |

So the MCP-level log is the only place "which client/account did this"
is actually recorded for the first version — the backend record itself
stays, as it is today, anonymous as to caller.

### 2.4 Error responses

| Case | HTTP (transport layer) | MCP-level shape | Validation/CLI exit code |
|---|---|---|---|
| Missing/invalid bearer token | `401 Unauthorized`, `WWW-Authenticate: Bearer resource_metadata="https://.../.well-known/oauth-protected-resource"` | request never reaches `tools/list`/`tools/call` | `2` (connectivity/auth failure) in any scripted check |
| Insufficient scope | `403 Forbidden`, body `{"error": "insufficient_scope", "required_scopes": [...]}` | same — rejected before the tool body runs | `2` |
| Invalid tool input (e.g. bad category, missing required field) | `200` (JSON-RPC transport succeeds) | `tools/call` result `isError: true`, content = pydantic validation message | `1` (contract/schema failure) |
| Inventory write rejected | `200` | `isError: true`, content names the unexpected field (§1.6) | `1` |
| Upstream (backend) failure/timeout | `200` | `isError: false`, structured result `{"outcome": "error"\|"timeout", ...}` (§1.1 — this is a tool-level outcome, not a transport error, exactly like today's `ToolOutcome.ERROR`/`TIMEOUT`) | `0` (the check itself ran correctly and observed a real outcome) |

**Where the scope check calls into logging (fifth pass — closes the
second Goldfish review's sole blocker):** the scope check runs in
`auth.py`, strictly *after* mcpauth's resource-server middleware has
already validated the bearer JWT's signature/issuer/audience/expiry —
so by the time `auth.py` evaluates a tool's `required_scopes`, the
verified `client_id` claim is already available; it's the same point
every other downstream check (including tool dispatch) receives it
from. `auth.py`'s scope-check function calls
`observability.record_invocation(...)` — the exact same function
`observability.py`'s tool-dispatch wrapper calls on every other
path, see §2.5 — immediately before returning the `403`, then returns
without ever calling into `tools/incidents.py`/`tools/inventory.py`.
This is one shared logging function with two call sites, never two
separate logging implementations. The "missing/invalid bearer token"
row above is *not* logged by this mechanism: mcpauth rejects that
request before any `client_id` claim has been verified, so there is no
attributable identity yet to log — this is exactly the boundary the
user's own instruction draws ("rechazos que puedan atribuirse a un
cliente autenticado"); an unauthenticated request is not one.

### 2.5 Logging

**Revised in the fifth pass** (second Goldfish review's blocker: the
earlier draft never stated where the logging hook sits relative to the
scope check, so a scope-rejected call could silently produce zero log
rows). One shared function, `observability.record_invocation(tool,
client_id, outcome, **context)`, is the *only* code in this server
that writes a log row. It is called from exactly two call sites, which
are mutually exclusive for any single `tools/call`:

1. **Early-rejection path**, in `auth.py`'s scope-check (§2.4) — called
   with `outcome="insufficient_scope"` immediately before `auth.py`
   returns its own `403`. Control never reaches the tool-dispatch
   wrapper on this path.
2. **Normal-dispatch path**, in `observability.py`'s tool-dispatch
   wrapper — the single Python callable registered with FastMCP for
   every tool in this server (see below for exactly how). It runs for
   every request that passed the scope check, receiving the raw,
   unvalidated arguments dict from the `tools/call` JSON-RPC payload —
   FastMCP never pre-validates these arguments itself before invoking
   this wrapper (see below). The wrapper's first action, before
   anything else, is to construct the tool's own pydantic `*Args`
   model from that raw dict inside its own `try/except
   ValidationError:`; a failure there is caught immediately and logged
   with `outcome="invalid_input"` (e.g. §1.6's `{"quantity": 5}` case,
   or an unknown `category` value in §1.2) before the tool body is
   ever reached. Only once that construction succeeds does the wrapper
   call the actual tool body against `backend_client.py`, producing
   one of the tool-body outcomes below.

**Why exactly one row, never zero, never two:** path (1) always
short-circuits — it returns its `403` directly and never calls the
dispatch wrapper — so for any single invocation, exactly one of the
two call sites runs, never both and never neither. A request that
fails the scope check cannot also reach the dispatch wrapper, and a
request that reaches the dispatch wrapper has, by construction,
already passed the scope check.

**Where the pydantic validation itself actually runs, and why
`tools/list`'s schema stays strict either way (sixth pass — resolves
the third Goldfish review's remaining gap):** the risk this closes is
that FastMCP's usual decorator sugar, `@mcp.tool()` applied to a
function with typed/pydantic parameters, has FastMCP itself infer the
JSON schema from those type hints for `tools/list` **and** validate
incoming `tools/call` arguments against that schema before ever
invoking the decorated function. If this server used that sugar
directly on each tool's real handler, a schema-invalid call would be
rejected by FastMCP itself, the dispatch wrapper above would never
run, and `invalid_input` would silently never be logged — the exact
class of bug just fixed for the scope check in §2.4, reopened here.

This server avoids that by **not** registering tools via
`@mcp.tool()`'s signature-inference path. Each tool is registered
explicitly with (a) its `parameters` (the schema `tools/list` publishes,
per `Tool.to_mcp_tool()`'s `input_schema=self.parameters`) set to the
pydantic model's own `model_json_schema()` output, generated once at
import time from the real `*Args` model (`CreateIncidentArgs`,
`UpdateIncidentFieldsArgs`, `UpdateIncidentStatusArgs`,
`QueryIncidentArgs`, `ListInventoryProductsArgs`), and (b) `fn` set to
`observability.py`'s dispatch wrapper itself, whose own Python
signature takes the raw arguments as `**kwargs: Any` — not as
typed/pydantic parameters. Because `fn`'s signature carries no type
hints for FastMCP to infer anything from, FastMCP has nothing of its
own to validate against before calling it: the explicitly supplied
`parameters` is exactly what `tools/list` publishes (the same strict
schema every tool table in §1 already shows, generated from the same
model used for validation), and `tools/call` hands the wrapper the raw
dict untouched. The schema published to external clients and the
validation actually enforced are therefore the same pydantic model,
applied at two different moments — schema generation once at startup,
validation inside the wrapper on every call — never two different
schemas.

**First implementation verification step — run, passed (sixth pass,
confirmed empirically against the pinned version):** `mcps/
incidents-inventory-mcp/spike/spike_test.py` runs this exact design
against the real, pinned `fastmcp==4.1.8` (installed from PyPI,
`uv sync` inside `mcps/incidents-inventory-mcp/`), driven by a real MCP
client (`fastmcp.Client`, in-memory transport — not a bare function
call) talking the actual `tools/list`/`tools/call` JSON-RPC surface.
Two findings, one confirming the design and one refining its exact
mechanism:

- **Confirmed:** `tools/list` returns the explicitly supplied strict
  schema byte-for-byte (`required: ["incident_id", "status"]`,
  `additionalProperties: false` both present and correct), and a
  schema-violating `tools/call` payload (missing `status`, carrying a
  forbidden extra field) still reaches the wrapper's own body exactly
  once — proven with a call counter, not inferred — which then reports
  `outcome="invalid_input"` from its own `try/except ValidationError`,
  never from FastMCP itself.
- **Refinement required:** `fastmcp.tools.Tool.from_function()` —
  and therefore `@mcp.tool()`, which calls it — raises `ValueError:
  "Functions with **kwargs are not supported as tools"` immediately,
  for *any* `**kwargs`-shaped or raw-`dict`-only handler, before a
  schema could even be attached or overridden. The
  `.model_copy(update={"parameters": ...})` override this pass
  originally proposed therefore never runs: construction fails first.
  The actual, now-verified mechanism is to skip `Tool.from_function()`
  entirely and construct `fastmcp.tools.function_tool.FunctionTool(
  name=..., parameters=SCHEMA, fn=dispatch_wrapper, run_in_thread=
  False)` directly — `FunctionTool` is itself a pydantic model with
  `parameters`/`fn` as plain, directly-settable fields; only the
  convenience classmethod imposes the signature-shape restriction that
  blocks this pattern. `server.py` must therefore register every tool
  in `mcps/incidents-inventory-mcp/tools/` this way (direct
  `FunctionTool(...)` + `mcp.add_tool(tool)`), not via the `@mcp.tool()`
  decorator used for ordinary typed tools elsewhere in the FastMCP
  ecosystem.

This spike passed outright, so the `Middleware`-based Option A fallback
from this pass's own analysis is not needed and is removed from the
build plan — kept only as a historical note in case a future FastMCP
upgrade (re-pinned per O-5) changes this behavior, in which case this
spike must be re-run before upgrading.

Each row records: `tool` (name), `client_id` (the verified OAuth
subject — never the raw token), `outcome`, `timestamp`, and `duration_ms`.

**Two outcome vocabularies, kept explicitly separate** so a single
ambiguous string never has to mean two different things:

- **MCP-layer outcomes** — decided inside this server, at or before
  tool dispatch, before any backend call is attempted: `insufficient_scope`
  (§2.4's scope-check rejection) and `invalid_input` (a pydantic
  validation failure on the tool's own input schema — e.g. §1.6's
  `{"quantity": 5}` case, or an unknown `category` value in §1.2).
- **Tool-body outcomes** — the existing, reused `ToolOutcome`
  vocabulary from the backend domain (`found`/`not_found`/`timeout`/
  `error`/`access_denied`, §1.1) — recorded only on the normal-dispatch
  path, and only once the tool's body has actually run against
  `backend_client.py`.

A given row's `outcome` is always drawn from exactly one of these two
vocabularies, never both — a call that is rejected at the MCP layer
(scope or schema) never reaches tool-body code that could produce a
`ToolOutcome` value, so there is no case where both kinds of outcome
could apply to the same row.

Storage and redaction are unchanged from the earlier draft: a
dedicated SQLite store, `data/process/mcp-incidents-inventory/
invocations.sqlite`, following the exact precedent of
`services/api/app/services/rag_agent/tracing.py` (one gitignored
SQLite file under `data/process/<name>/`, not Supabase). The raw bearer
token, the backend-internal JWT, and the service account password are
never written to this log or to any `logging` call — `observability.py`
redacts any field literally named `authorization`/`token`/
`access_token`/`password` as defense in depth, mirroring
`tracing.py`'s own "never a stack trace or credentials" rule.

**New acceptance test (fifth pass)**,
`test_tools_integration.py::test_insufficient_scope_rejection_logs_exactly_once`
— lives in the existing integration-test file from §1.1's package
layout (requires a live backend, skipped by default, same convention
as every other test in that file):

1. Call `tools/call` for `update_incident_status` with a valid OAuth
   test token scoped only to `incidents:read` (missing the required
   `incidents:status`).
2. Assert the response matches §2.4's `insufficient_scope` shape —
   `403`, body `{"error": "insufficient_scope", "required_scopes":
   ["incidents:status"]}`.
3. Assert, via a spy/mock on `tools/incidents.py`'s
   `update_incident_status` handler (the same monkeypatch/`AsyncMock`
   pattern §2.6's `test_write_argument_rejected_before_any_backend_call`
   already uses), that the tool body was **never called**
   (`mock.assert_not_called()`) — the rejection happened in `auth.py`,
   before dispatch.
4. Query the invocations store and assert **exactly one** row exists
   for this call: `tool="update_incident_status"`, `client_id` equal
   to the test token's known fixture subject, and
   `outcome="insufficient_scope"`.

Together with §2.6's existing unit test (which proves the inventory
write-rejection path never reaches the backend), this closes both
halves of the traceability requirement: a rejection attributable to an
authenticated client — whether a scope failure or a schema failure —
is logged exactly once, with its real identity, before any tool body
or backend call ever runs.

### 2.6 Proving zero backend requests for a rejected inventory write (new)

**Added in the third pass** (Goldfish Finding 2): the earlier draft's
"confirm via the backend's own request log that no `POST
/inventory/orders/*` call occurred" is not something this repository
can produce — re-verified in this pass, `services/api/app/main.py`
registers only `CORSMiddleware` and a generic `Exception` handler, no
request-logging middleware of any kind. A Playground session has no
backend log to point at. The actual proof that zero backend requests
happened must come from the automated test, not from log inspection:

`test_tools_unit.py::test_write_argument_rejected_before_any_backend_call`
— calls `list_inventory_products` through the MCP server's own
in-process tool-dispatch path, with a **valid** OAuth test token
carrying the correct `inventory:read` scope (this test isolates the
schema/`invalid_input` path from §2.5's separate
`test_insufficient_scope_rejection_logs_exactly_once` test — the token
here must never itself be the reason for the rejection), sending
`{"quantity": 5}` as the call's arguments, after replacing
`backend_client`'s HTTP method (`httpx.AsyncClient.get`, or the
specific `backend_client.list_inventory_products` wrapper — whichever
this tool actually calls, §1.1) with a `unittest.mock.AsyncMock`/pytest
`monkeypatch` spy. **Extended in the sixth pass** to close the
`invalid_input` logging/schema gap the third Goldfish review's
follow-up check raised: the test now asserts four things, all
required, not any subset:

1. The MCP call result is `isError: true` with the exact content shape
   from §1.6 (the expected validation error reaches the calling MCP
   client).
2. The spy/mock was never awaited/called (`mock.assert_not_called()`)
   — i.e. pydantic's `extra="forbid"` rejection happened before
   `tools/inventory.py`'s body ever reached `backend_client`, so no
   HTTP request to the Inventory Manager was even attempted.
3. Querying the invocations store shows **exactly one** row for this
   call: `tool="list_inventory_products"`, `client_id` equal to the
   test token's known fixture subject, and
   `outcome="invalid_input"` — proving the dispatch wrapper's own
   pydantic validation (§2.5, sixth pass) is what actually caught and
   logged this rejection, not an unlogged path inside FastMCP itself.
4. A `tools/list` call made against the same running server fixture
   (same test, or an adjacent test in `test_tools_unit.py` sharing it)
   returns `list_inventory_products`'s `inputSchema` unchanged from
   §1.6's empty-properties/`additionalProperties: false` shape —
   confirming the explicit-schema, raw-dict-`fn` registration from
   §2.5 did not, as a side effect of accepting unvalidated arguments,
   loosen or hide the schema `tools/list` actually publishes to
   external clients.

This is the one and only source of the "zero backend requests" claim,
and (together with §2.5's spike) of the "`invalid_input` rejections by
an authenticated client are logged exactly once, before any backend
call" claim, anywhere in this document. §3.4's Playground test #7
(below) keeps a place in the manual Playground run, but only to
record the **visible error** a human tester sees (`isError: true` +
its message) as qualitative, manual evidence that the rejection is
observable end-to-end through a real remote MCP client — Playground
has no way to assert "and the backend was never called" or "and
exactly one log row exists," and this document no longer claims it
does for either.

---

## 3. MCP Playground validation

### 3.1 Starting the service in Codespaces

1. Open the repository in a GitHub Codespace.
2. `cd mcps/incidents-inventory-mcp && uv sync` (own `pyproject.toml`,
   §1.1/§0.5).
3. Copy `.env.example` → `.env`, fill in `MCP_BACKEND_BASE_URL` (the
   running `services/api` instance — in the same Codespace, started per
   `services/api/README.md`), the OAuth issuer settings (§O-1), and the
   MCP service-account credentials (§1.1).
4. `uv run server.py` — binds `MCP_SERVER_HOST:MCP_SERVER_PORT`
   (default `0.0.0.0:8800`, following the `.env.example` style already
   used for `AGENT_TOOL_TIMEOUT_SECONDS`).

### 3.2 Port forwarding

In the Codespace's **Ports** panel, forward `8800`, set its visibility
to **Public** (MCP Playground connects from outside the Codespace), and
copy the forwarded URL (`https://<codespace-name>-8800.app.github.dev`).

### 3.3 Connecting the Playground

Point MCP Playground's "Server URL" at the forwarded URL. Supply OAuth
credentials per the chosen provider's client-credentials flow (§O-1) —
Playground performs the OAuth dance itself and attaches the resulting
bearer token to every request; no token is pasted manually once this is
configured.

### 3.4 Test matrix

| # | Case | Input | Expected result | Evidence to save |
|---|---|---|---|---|
| 1 | List tools, no credentials | `tools/list`, no `Authorization` header | `401` + PRM `WWW-Authenticate` | `curl -i` output, saved as `evaluations/playground/list-no-auth.txt` |
| 2 | `query_incident` happy path | `{"ticket_id": "67982737-c496-4cc3-8a79-4106458458ad"}` (real captured id, §1.4) | `outcome: "found"`, ticket fields match `IncidentResponse` | saved request/response JSON |
| 3 | `create_incident` happy path | §1.2's example payload | `outcome: "found"`, new `incident.id` is a uuid4, `status: "open"` | saved request/response JSON |
| 4 | `update_incident_status` legal transition | `{"incident_id": "<id from #3>", "status": "in_progress"}` | `outcome: "found"`, `status: "in_progress"` | saved request/response JSON |
| 5 | `update_incident_status` illegal transition | same id, `{"status": "resolved"}` without a prior `in_progress` step, no score | `isError: true`, message names the illegal transition | saved tool-error content |
| 6 | `list_inventory_products` happy path | `{}` (no arguments — the tool takes none, §1.6) | `outcome: "found"`, `products` includes the seeded row `sku: "BRS-MED-001"`, `category: "Meat"` (§0.2) | saved request/response JSON |
| 7 | Inventory write rejection | `{"quantity": 5}` | `isError: true`, content names the unexpected field (§1.6) — this row records the *visible* error only; the "zero backend requests" guarantee is proven by the automated test in §2.6, not by anything observable in Playground | saved tool-error content |
| 8 | Insufficient scope | token with only `inventory:read`, call `create_incident` | `403 insufficient_scope` | saved HTTP response |
| 9 | Call with invalid token | expired/garbled bearer token | `401` + PRM header | saved HTTP response |

### 3.5 Executed in this pass — real Keycloak, real backend, real MCP server; NOT the hosted Playground UI

**Honesty check before the results below:** this session runs on the
developer's local machine (macOS, Docker Desktop), not inside a GitHub
Codespace, and has no browser to drive the hosted MCP Playground
product itself. What *was* run is the identical wire protocol
(`tools/list`/`tools/call` over streamable HTTP, with a real OAuth
bearer token from a real IdP) that Playground would exercise, driven
directly via `fastmcp.Client`/`curl` against `http://localhost:8100`
instead of a Codespaces-forwarded public URL. This closes O-1 and O-7's
"is the plumbing real" question completely, but does **not** substitute
for actually opening Playground's UI against a `*.app.github.dev` URL —
see the blocker note at the end of this section for exactly what that
last step still requires.

**O-1 — Keycloak, issuer, JWKS, token claims (all verified for real):**
a `keycloak` service was added to `docker-compose.yml` (`quay.io/keycloak/
keycloak:26.0`, `start-dev`, bound to `127.0.0.1:8180`) and started. A
`brasaland-demo` realm, four client scopes (`incidents:read`,
`incidents:write`, `incidents:status`, `inventory:read`), and a
`mcp-agent` service-account client were created via the real Keycloak
Admin REST API (not simulated). Verified directly:
- `GET http://localhost:8180/realms/brasaland-demo/.well-known/openid-configuration` → `200`, with a real `jwks_uri`.
- That `jwks_uri` → `200`, a real JWK set.
- A `client_credentials` token request for `mcp-agent` → decoded JWT has `scope: "incidents:status incidents:write inventory:read incidents:read ..."` (all four, present), `aud: ["incidents-inventory-mcp", "account"]` (an explicit audience mapper was added for this), `azp: "mcp-agent"`.
- `auth.build_mcp_auth()` itself (not a hand-rolled curl check) called against this issuer — which surfaced a real bug: `mcpauth==0.1.1`'s `fetch_server_config()` is **synchronous**, not async as the design text assumed; `await`-ing it raised `TypeError: object AuthServerConfig can't be used in 'await' expression`. Fixed in `auth.py`/`server.py` (removed the `await`); re-run succeeded, returning the real `issuer`/`jwks_uri`/`token_endpoint`.

**O-7 — service account provisioning and login (verified for real):**
`seed_mcp_service_account.py` (new, mirrors `seed_users.py`'s pattern)
was run with `MCP_BACKEND_SERVICE_EMAIL`/`MCP_BACKEND_SERVICE_PASSWORD`
read from the environment (a generated 24-byte secret, never written
into this document or any committed file) against the real configured
backend database — it created a real `role: "user"` row. The real
backend (`uvicorn app.main:app`) was started locally, and
`backend_client._ensure_token()` — the exact code the MCP server runs —
was called directly: it logged in successfully and then called the
real `GET /inventory/products`, getting `200` with the 5 real seeded
products. Both O-1 and O-7 move from "environment pending" to **done**,
for this local demo environment.

**A second real bug found and fixed while wiring the live server:**
`build_app()` appended `mcp_auth.metadata_route()` onto the *same*
Starlette instance already wrapped in the bearer-auth middleware —
Starlette's `BaseHTTPMiddleware` wraps that instance's entire dispatch,
so the supposedly-public PRM endpoint itself returned `401` (confirmed
by curling it before the fix). Fixed by mounting the bearer-wrapped
FastMCP app under an **outer**, unprotected Starlette app that also
carries the metadata route, reusing `inner_app.router.lifespan_context`
so the inner app's session-manager startup/shutdown still runs. Re-
curled after the fix: PRM → `200`, no token required.

**Test matrix results (§3.4), executed against the real server:**

| # | Case | Observed result |
|---|---|---|
| 1 | List tools, no credentials | `401` with `WWW-Authenticate: Bearer resource_metadata="<public origin>/.well-known/oauth-protected-resource/mcp"`; following that URL without a token returned `200` with `resource` equal to the public Codespaces `/mcp` URL (`mcp-demo.py check`, public port 8100) |
| 2 | `query_incident` happy path | Ran against a freshly created real incident instead of the fixture id (not yet captured at the time of this run) — `outcome: "found"`, full `IncidentResponse` fields returned |
| 3 | `create_incident` happy path | `outcome: "found"`, real uuid4 `id`, `status: "open"` |
| 4 | `update_incident_status` legal transition | `open → in_progress`: `outcome: "found"`, `status: "in_progress"` |
| 5 | `update_incident_status` illegal transition | `open → resolved` over the public Codespaces URL (`python scripts/mcp-demo.py check`): `isError: true`, reason "Cannot transition…" preserved in `error_message`; re-querying the incident showed it still `open`, and a following `in_progress` update succeeded |
| 6 | `list_inventory_products` happy path | `outcome: "found"`, 5 real products |
| 7 | Inventory write rejection | `{"quantity": 5}` → our `isError: true` field + pydantic `extra_forbidden` detail; **and** the invocations log shows exactly one row (`list_inventory_products`, `client_id: "mcp-agent"`, `outcome: "invalid_input"`) with no corresponding backend request |
| 8 | Insufficient scope | A second real client (`mcp-agent-readonly`, scope `incidents:read` only) calling `update_incident_status` → our `isError: true` field + `{"error": "insufficient_scope", "required_scopes": ["incidents:status"]}`; invocations log shows exactly one row, `client_id: "mcp-agent-readonly"`, `outcome: "insufficient_scope"` |
| 9 | Invalid token | `Bearer invalid-demo-token` → `401` over the public URL (`mcp-demo.py check`) |

**A real implementation gap found by actually running this (not by
re-reading the spec):** rows 7 and 8's rejections carried a plain `
"isError": true` key *inside our own returned dict*, but this was **not**
the MCP wire protocol's own `CallToolResult.isError` flag —
`fastmcp.Client`'s `result.is_error` read `False` for both. A real
Playground session would likely have rendered these as successful calls
with error-shaped content, not as flagged tool errors. **Fixed in the
next pass — see §3.6.**

### 3.6 `isError` protocol-flag fix and HTTP regression (new pass)

**The fix.** Both rejection sites now return a real
`fastmcp.tools.ToolResult(structured_content=..., is_error=True)`
instead of a plain dict with an `"isError"` key:
- `observability.dispatch()`'s invalid_input path (`mcps/
  incidents-inventory-mcp/observability.py`).
- `server.py`'s `_make_entrypoint()._entrypoint`, on
  `auth.InsufficientScopeError`.

This works because `FunctionTool.run()` → `convert_result()` passes a
`ToolResult` through unchanged into `to_mcp_result()`, which — since
`is_error=True` — round-trips it through a real `CallToolResult(
is_error=True, ...)`, the actual value `fastmcp.Client`'s
`result.is_error` and langchain-mcp-adapters' `ToolMessage.status` read
(verified by reading `fastmcp==4.1.8`'s `tools/base.py` and
`tools/function_tool.py` directly, not assumed).

**HTTP regression test (new): `mcps/incidents-inventory-mcp/tests/
test_protocol_error_flag.py`.** Drives the real server over a **real
TCP socket** (`uvicorn` in a background thread +
`fastmcp.Client(transport="streamable_http")`), not the in-memory
transport the rest of the suite uses — proving the flag survives actual
wire serialization. Three cases, auth bypassed via a patched
`server._current_auth_info()` returning a crafted, already-verified
`AuthInfo` (token verification itself needs live Keycloak, already
covered manually below):
1. Valid scope (`inventory:read`) + a write-shaped `quantity` argument → `result.is_error is True`, `result.structured_content["error"] == "invalid_input"`, zero backend requests, exactly one `invalid_input` audit row.
2. Valid token, missing scope (`incidents:read` calling `update_incident_status`, which needs `incidents:status`) → `result.is_error is True`, exactly one `insufficient_scope` audit row.
3. Valid, in-scope listing (control case) → `result.is_error is False`.

All three pass: `18 passed` (15 prior + these 3) in
`mcps/incidents-inventory-mcp`'s full suite. The pre-existing unit test
asserting the old `result["isError"]` shape
(`tests/test_auth_and_audit.py::test_invalid_input_rejected_before_backend_call_logged_exactly_once`)
was updated to assert `result.is_error`/`result.structured_content`
instead.

**Verified against the real stack, not just the regression test.**
Keycloak (still running locally from §3.5), the real backend, and the
real MCP server were started together again — fresh client secrets
regenerated for `mcp-agent` (full scope) and `mcp-agent-readonly`
(`incidents:read` only) via the Keycloak Admin API, a fresh service
account provisioned, real `client_credentials` tokens obtained — and
`fastmcp.Client` confirmed over real HTTP:
- Quantity-rejection: `result.is_error == True`, `structured_content ==
  {"error": "invalid_input", "detail": [...pydantic extra_forbidden...]}`.
- Insufficient-scope: `result.is_error == True`, `structured_content ==
  {"error": "insufficient_scope", "required_scopes": ["incidents:status"]}`.
- Valid listing: `result.is_error == False`.

**LangGraph recognizes the rejection as a tool error — confirmed, and a
second real bug found in the process.** Calling the tool the way
`langchain-mcp-adapters` expects a `ToolNode` to (`.ainvoke()` with a
`ToolCall`-shaped dict: `{"name", "args", "id", "type": "tool_call"}`,
not bare kwargs) against the real server returns a real
`ToolMessage(status="error")` for both rejection cases and `status=
"success"` for the valid listing — this is exactly LangChain's own
tool-error vocabulary, so the fix is recognized correctly one layer up,
not just at the raw MCP-client level.

While proving this, a **second, more serious, previously-undiscovered
bug** was found in `services/api/app/services/rag_agent/mcp_client.py`:
`acall_tool()` called `.ainvoke(kwargs)` with bare kwargs (not a
`ToolCall` dict) — and that invocation shape **never returns a dict**.
Confirmed empirically against the real server: it returns
`list[ContentBlock]` on **every** call, success included. The function's
`isinstance(result, dict)` check was therefore always `False` in real
life, so **every real tool call — not only rejections — was silently
turned into `outcome="error"`** before this pass, regardless of what the
MCP server actually returned. The existing graph tests never caught this
because they mock `mcp_client.call_tool` directly and never exercise
`langchain-mcp-adapters`' real return shape.

**Fix applied to `mcp_client.py`:** `acall_tool()` now invokes via the
same `ToolCall`-dict shape used above, reads the resulting
`ToolMessage.status`/`.content`, parses the JSON text block into a dict,
and — on `status == "error"` — translates the MCP server's rejection
shape (`{"error": ..., ...}`) into the tool's own outcome vocabulary
(`{"outcome": "error", "error_message": ...}`), so `graph.py`'s
`result["outcome"]` lookups never `KeyError` on a rejection. Re-verified
against the real server/Keycloak/backend stack: valid listing →
`outcome: "found"`, 5 products; quantity rejection → `{"outcome":
"error", "error_message": "invalid_input"}`; insufficient scope →
`{"outcome": "error", "error_message": "insufficient_scope"}`.

Full regression after both fixes: `mcps/incidents-inventory-mcp` — 18/18
passing. `services/api` — 389/389 passing (`uv run pytest`, including
`tests/test_rag_agent_graph.py`/`tests/test_inventory_tool.py`, which
pass unchanged since the mocked contract they assert against didn't
change — only the real adapter call shape did).

**Playground UI itself:** not run this pass either, for the same reason
as §3.5 — this session has no GitHub Codespace and no browser tool. The
next step is unchanged: open an actual Codespace, forward port `8100`
publicly, and repeat the test matrix (now all 9 cases, including the
isError flag) from Playground's hosted UI.

**What is still genuinely blocked, and the exact next step:** actually
opening MCP Playground's hosted UI against a GitHub Codespaces-forwarded
public URL. This local environment is not a Codespace (no `CODESPACES`
env var) and this session has no browser tool to drive Playground's UI
even if it did, so test cases 1–9 above were reproduced via direct
protocol calls, not via Playground itself. Concrete next step: from
inside an actual GitHub Codespace for this repo, run `docker compose up
-d keycloak backend` + `mcps/incidents-inventory-mcp/.venv/bin/python
server.py`, forward port `8100` as **Public** in the Ports panel, open
MCP Playground, point it at the forwarded `https://<codespace>-8100.
app.github.dev/mcp` URL, and repeat cases 1–9 there — everything these
cases need (a real OIDC provider, a real provisioned service account,
a real running server) is now demonstrated working end to end, so this
remaining step is purely "run the same thing from inside Codespaces
with Playground's UI in a browser," not an unresolved design or
plumbing question.

---

## 4. LangGraph migration

### 4.1 What gets replaced

- `graph.py:query_tool_node` (lines 115–141) is rewritten to call the
  MCP tools — loaded once via
  `langchain_mcp_adapters.client.MultiServerMCPClient` (or
  `load_mcp_tools`) configured with the new server's URL and the
  cached OAuth token (§2.3) — instead of importing and calling
  `query_ticket()`/`query_inventory()` directly.
- **Ticket path** (`tool_name == "incident_ticket"`): unchanged in
  shape. The MCP tool output schema (§1.5) is byte-identical to
  today's `json_safe(TicketQueryResult)` dict, so `query_tool_node`'s
  output assembly and **all of `compose.py` stay unchanged for this
  path** — only where `tool_result`'s dict comes from changes.
- **Inventory path** (`tool_name == "inventory"`) — **revised in the
  third pass**, because §1.6's `list_inventory_products` now takes no
  arguments, unlike the in-process `InventoryQueryArgs` it replaces.
  `question_router.py:classify()` is unchanged in structure and still
  builds a validated `InventoryQueryArgs` (`product_id`/`sku`/`name`/
  `category`/`country`/`city`) as `tool_args`, because that's the
  router's own best-effort reading of the question — but those filters
  can no longer be sent over the wire to the MCP tool. To avoid
  silently dropping filtering behavior that exists today,
  `query_tool_node` must apply `tool_args`' already-validated criteria
  **client-side**, against the full `products` array the MCP tool
  returns, before building `state["tool_result"]`:
  - if `tool_args.product_id`/`sku` is set and exactly one product in
    the list matches, assemble the same `{"outcome": "found",
    "product": {...}, "matches": null}` shape as today;
  - if looser filters (`name`/`category`/`country`/`city`) match
    1..N products (capped at the existing `MAX_SEARCH_RESULTS = 5`,
    `tools/contracts.py`'s sibling constant, re-declared here since the
    MCP tool no longer owns that limit), assemble `{"outcome": "found",
    "matches": [...]}`;
  - if nothing matches, `{"outcome": "not_found"}`.

  This keeps `compose.py` genuinely unchanged (it only ever reads
  `tool_result["outcome"]`/`["product"]`/`["matches"]`), at the cost of
  `query_tool_node` now doing a small amount of filtering logic it
  didn't need to do before. This is a deliberate, documented behavior
  trade-off of narrowing §1.6 to an argument-free v1 tool, not an
  oversight — see the new note in §4.4 and open decision O-2's
  neighbour, O-8, below.
- **Retired** once the MCP path is verified (§4.3): both
  `services/api/app/services/rag_agent/tools/incident_ticket.py` and
  `tools/inventory.py` — not merely left unused, deleted, so there is
  exactly one code path from the agent to the Incident/Inventory
  Managers. `tools/contracts.py`'s `ToolOutcome`/`json_safe` stay (the
  new MCP-calling `query_tool_node` still needs the same enum and
  conversion helper).

### 4.2 Trace from router to MCP

```
question_router.classify(question)
    -> RouteDecision(route="tool"|"both", tool_name="incident_ticket"|"inventory",
                      tool_args={...})          # unchanged, §4.1

graph.py:query_tool_node(state, config)
    # ticket path — unchanged shape
    -> mcp_client.call_tool(name="query_incident", arguments=state["tool_args"])
    -> tool_result = json-decoded MCP result content   # same shape as today's dict

    # inventory path — revised, §4.1
    -> mcp_client.call_tool(name="list_inventory_products", arguments={})   # NO filters sent
    -> products = json-decoded MCP result content["products"]
    -> tool_result = _filter_products_client_side(products, state["tool_args"])  # NEW helper, §4.1

compose.compose_tool_only_answer(tool_name, tool_result)   # unchanged for both paths
```

### 4.3 Verifying a single active path to Incidents Manager

**Revised in the third pass** (Goldfish Finding 5): the earlier draft's
AST scan covered only `services/api/app/services/rag_agent/` while
claiming an unqualified "single active path" guarantee. The guarantee
this document actually commits to, precisely: **from the LangGraph
agent's real entry point, `POST /api/v1/agent/query` →
`app/routers/agent.py:query_agent` → `app.services.rag_agent.graph.run_query`,
Incidents Manager is reachable by exactly one active route, and that
route is MCP.** This is a statement about reachability from one named
entry point, not about every file in the repository — `app/tasks/incidents.py`
(the Celery CSV-import task) also imports `app.services.incidents.analyze`,
and that import is deliberately **out of scope**: it is reachable only
from `POST /api/v1/incidents/analyze`, a different router entirely,
never from the agent's entry point, and this migration does not touch
it.

**Modules actually inspected to establish this**, re-verified in this
pass by reading each file's own import list:

| Module | Imports `app.services.incidents` / `app.routers.inventory`? |
|---|---|
| `app/routers/agent.py` (the entry point itself) | No — only `kb_rag`, `tracing`, `graph.run_query`, `schemas` |
| `rag_agent/graph.py` | No directly; imports `tools/incident_ticket.py` and `tools/inventory.py`, which do |
| `rag_agent/kb_rag.py` | No |
| `rag_agent/tracing.py` | No |
| `rag_agent/checkpointing.py` | No |
| `rag_agent/compose.py` | No (only `kb_rag`) |
| `rag_agent/state.py` | No |
| `rag_agent/question_router.py` | No (only the two tools' pydantic arg classes, not the service modules) |
| `rag_agent/tools/contracts.py` | No |
| `rag_agent/tools/incident_ticket.py` | **Yes** — `get_incident_by_id`, `list_incidents` (the module §4.1 retires) |
| `rag_agent/tools/inventory.py` | **Yes** — `current_stock`, `to_product_response` via `app.routers.inventory` (the module §4.1 retires) |

So today, before migration, the two tool modules are the *only*
reachable importers of either service from this entry point — which is
exactly what makes an import-absence check meaningful here instead of
coincidentally narrow. The acceptance test (e.g.
`services/api/tests/test_rag_agent_mcp_migration.py`, run as part of
the same suite `test_rag_agent_graph.py` already belongs to) must do
two things, not one:

1. **Static check**, scoped explicitly to the modules in the table
   above (everything imported, transitively, by
   `app/routers/agent.py`) — `ast`-parse each one and assert none
   imports `app.services.incidents` or `app.routers.inventory`. This
   subsumes, rather than replaces, §1.6's narrower "no write function
   imported" check.
2. **Dynamic check from the real entry point**, not just an import
   scan: call `query_agent`/`run_query` directly (not through `httpx`;
   an in-process call with a mocked current-user dependency is enough)
   with the real `tool_question` fixture's question text
   (`tests/pipelines/fixtures/rag_agent_traces/tool_question.json`),
   with three patches active:
   - `graph.py`'s MCP client call (`mcp_client.call_tool`, §4.2) is
     mocked to return a canned `query_incident` result — assert it
     **was called** with `name="query_incident"`.
   - `app.services.incidents.get_incident_by_id` and `list_incidents`
     are each wrapped to raise `AssertionError` if called at all —
     this is the actual proof that the old in-process path is gone,
     not merely unreferenced in source; it fails loudly if some other
     code path still reaches them.
   - the RAG-only fixture question (`supported_question.json`) is run
     in the same test with the same three patches active, and asserts
     the **MCP mock was never called either** — proving the RAG-only
     route still never touches Incidents/Inventory Manager at all,
     migrated or not (§4.4's regression check, reusing the same
     patches).

Before the retirement step in §4.1, both the static check and the
"`get_incident_by_id` must not be called" dynamic check are expected to
fail (the old tool modules still exist and are still the ones actually
called) — this test is the acceptance gate for calling the migration
complete, not a pre-existing check.

### 4.4 Regression checks

Reusing the existing offline-evaluation fixtures
(`tests/pipelines/fixtures/rag_agent_traces/`, built in the prior phase
of this agent work), and the same dynamic entry-point test described in
§4.3:

- **RAG-only regression**: re-run the `supported_question` scenario
  ("¿Cuántos puntos necesito acumular en Brasa Points antes de poder
  canjearlos?") after the migration and assert the trace shows **no**
  `query_tool` node at all (route stayed `rag`) — proving the MCP
  migration changed nothing about a question that never needed a tool.
  §4.3's dynamic check additionally asserts the MCP client mock is
  never invoked for this question, not just that the trace looks
  unchanged.
- **Tool-required regression (ticket path)**: re-run the
  `tool_question` scenario (the real ticket lookup, same question text
  as the existing fixture) and assert (a) the trace's `query_tool` node
  now shows a new field, `tool_transport: "mcp"` (added to `graph.py`'s
  traced output specifically to distinguish pre/post-migration
  captures — the pre-migration fixture keeps `tool_transport:
  "in_process"` for comparison, never silently overwritten), and (b)
  the final `outcome` and `answer` content are equivalent to the
  pre-migration capture for the same real ticket. The new capture is
  saved as `tests/pipelines/fixtures/rag_agent_traces/tool_question_mcp.json`,
  parallel to (not replacing) the existing one, via the same
  `tests/pipelines/capture_rag_agent_traces.py` script, extended with an
  `--mcp` flag that points `run_query` at the MCP-backed graph build.
- **Inventory-path regression (new in this pass)**: because §1.6/§4.1
  changed the inventory tool's own contract (no more server-side
  filters), there is no pre-migration "equivalent answer" baseline to
  diff against for an inventory question the way there is for the
  ticket path — the fairest regression check is behavioral, not
  byte-equal: run a real inventory question (e.g. "¿cuánto stock queda
  del Churrasco Brasaland Medellín?") pre- and post-migration and
  assert both resolve to `outcome: "found"` naming the same
  `sku: "BRS-MED-001"` product with the same `current_stock` value —
  the *mechanism* changed (client-side filtering over an unfiltered
  MCP list call, §4.1), but the question router's own matching
  criteria, and therefore the answer, should not.
- **Client-side filter positive/negative pair (new, fourth pass, O-8
  closed):** a direct unit test on `_filter_products_client_side`
  (§4.1/§4.2), independent of any question/router text, using the real
  seeded catalogue (`seed_inventory.py:28-34` — all five rows share
  `category="Meat"`, but each has a distinct `sku`/`city`, so a `sku`
  filter is a clean discriminator): feed it the full 5-row
  `list_inventory_products` response and `tool_args={"sku":
  "BRS-MED-001"}`. Assert (a) **positive** — the result is
  `{"outcome": "found", "product": {"sku": "BRS-MED-001", "name":
  "Churrasco Brasaland Medellín", "city": "Medellín", ...}, "matches":
  null}`, and (b) **negative** — the same result's `product` is *not*
  `"BRS-BOG-001"` (Bogotá) or any of the other three seeded SKUs, i.e.
  the filter actually excludes the other rows rather than, say,
  returning the first row of an unfiltered list by coincidence. A
  second case with a looser filter that matches more than one row
  (e.g. `{"category": "Meat"}`, matching all five) asserts
  `outcome: "found"`, `matches` has exactly 5 entries (capped at
  `MAX_SEARCH_RESULTS`, §4.1, so this also doubles as the cap's own
  regression once the catalogue exceeds 5 rows), `product: null`.

---

## 5. Requirements → files/symbols → acceptance test

Three kinds of rows, per the user's fourth-pass instruction, so "closed
and implementable," "cannot proceed without more repo work or a human
choice," and "would already be implementable but isn't runnable yet in
a given environment" are never conflated:

- **Decisión cerrada** — the design question is settled (this pass);
  the row names the acceptance test that proves the implementation
  matches the settled decision.
- **Bloqueo de diseño** — nothing left in this category after the
  fourth pass; see the note below the table.
- **Requisito de entorno pendiente (Playground)** — the design is
  settled, but actually *running* §3's Playground session needs an
  operational step (deploying/registering something, provisioning a
  credential) that hasn't happened in any environment yet.

| Requirement | Files / symbols | Acceptance test | Category |
|---|---|---|---|
| MCP server under `mcps/`, remote-reachable, Playground-compatible | `mcps/incidents-inventory-mcp/server.py` | §3 Playground session completes test #1–#9 | Decisión cerrada (O-4) |
| Create / edit-fields / status tools, status only via `PATCH .../status` | `tools/incidents.py: create_incident, update_incident_fields, update_incident_status` | §3 tests #3, #4, #5; `IncidentUpdate` has no `status` field (existing schema, `schemas.py:116-124`); `create_incident`'s schema excludes `status` (§1.2, O-2) | Decisión cerrada (O-2) |
| Inventory read tool, explicit write rejection, verified no write call upstream | `tools/inventory.py: list_inventory_products` (no arguments, §1.6); `backend_client.py` (only `list_inventory_products` imported) | §3 test #7 (visible error, manual); `test_tools_unit.py::test_write_argument_rejected_before_any_backend_call` (§2.6 — the actual zero-backend-requests proof, via spy/mock) + its AST-import-scan sibling (§1.6) | Decisión cerrada |
| Per-tool name/description/schema/scope/endpoint/errors, externally discoverable | §1.2–§1.6 tables | `tools/list` response inspected in Playground (§3.3) | Decisión cerrada |
| mcpauth resource-server mode, PRM, bearer JWT validation, FastMCP auth excluded | `mcps/incidents-inventory-mcp/auth.py` | §3 tests #1, #8, #9 | Decisión cerrada |
| OAuth/OIDC provider identity | §0.4 (confirmed: none exists today), §6 O-1 | — (process/infra choice, no code-level acceptance test of its own) | Decisión cerrada (O-1: Keycloak for v1) |
| **Keycloak actually reachable, with a realm/client config issuing tokens with the right audience/scopes** | `docker-compose.yml`'s `keycloak` service (§6 O-1) | §3.5 — verified for real: issuer discovery, JWKS, and a `client_credentials` token's `aud`/`scope`/`azp` claims. **Remaining, narrower gap:** this ran against `localhost:8180`, not a GitHub Codespaces-forwarded public port, and was never opened in Playground's hosted UI — see §3.5's closing paragraph for the exact next step | **Requisito de entorno pendiente, narrowed (O-1)** |
| Per-tool least privilege, enforced where mcpauth's own API can't express it | `auth.py: REQUIRED_SCOPES`, `check_scope()` — called from each tool's dispatch closure in `server.py`, **not** via `mcpauth.bearer_auth_middleware(required_scopes=...)`, which applies one fixed scope list to the whole mounted endpoint and has no per-tool notion at all (see `auth.py`'s module docstring) | §3.4 test #8, executed for real in §3.5 against a second real client scoped to `incidents:read` only, calling `update_incident_status` — `403`-equivalent `insufficient_scope` + exactly one logged row | Decisión cerrada |
| Access token reaching the LangGraph agent documented; service-level (not per-end-user) for v1 | §2.3 | manual review; `graph.py`'s MCP client construction code (post-migration) matches §2.3 | Decisión cerrada (O-3) — end-user delegation explicitly left unresolved, not a blocker for v1 |
| Distinct error responses (missing/invalid token, insufficient scope, invalid input, inventory write, upstream failure) | §2.4 table | §3 tests #1, #5, #7, #8, #9 | Decisión cerrada |
| Per-invocation logging, no secrets logged; OAuth-client identity vs. backend-actor identity kept distinct; scope **and** schema (`invalid_input`) rejections by an authenticated client each logged exactly once, before (or without ever reaching) the tool body | `observability.py`'s shared `record_invocation`, called from `auth.py`'s scope-check (early-rejection path) and `observability.py`'s dispatch wrapper — registered with FastMCP via an explicit `inputSchema` + a raw-dict `fn` so FastMCP never pre-validates/pre-rejects before the wrapper runs (§2.4, §2.5, sixth pass) | `test_tools_integration.py::test_insufficient_scope_rejection_logs_exactly_once` (§2.5, fifth pass) + `test_tools_unit.py::test_write_argument_rejected_before_any_backend_call`'s four assertions (§2.6, sixth pass: isError, zero backend calls, exactly one `invalid_input` log row, `tools/list` schema unchanged) + a unit test asserting a logged row never contains the literal token/password fixture value + §2.5's first-implementation spike confirming the pinned FastMCP version's actual pre-dispatch behavior | Decisión cerrada — with the flagged contradiction in §2.3 (backend persists no actor field at all today, for any caller), and conditional on the sixth-pass spike confirming the assumed FastMCP registration behavior (documented fallback in §2.5 if it doesn't hold) |
| Internal MCP→backend service account: provisioning, role, credential delivery, JWT renewal | §1.1, §6 O-7 | unit test for the login/refresh helper (mocked backend) | Decisión cerrada (O-7) |
| **The service account actually created/provisioned in a given environment** | `seed_mcp_service_account.py` (new, §6 O-7) run once | §3.5 — run for real against a local backend; `backend_client._ensure_token()` logged in and called a real endpoint successfully. **Remaining, narrower gap:** only provisioned in this local demo environment, not yet in whatever environment a Codespaces/Playground session would use | **Requisito de entorno pendiente, narrowed (O-7)** |
| `langchain-mcp-adapters` replaces the direct call; old code retired in the same delivery | `graph.py:query_tool_node`; deletion of `tools/incident_ticket.py`/`tools/inventory.py` | §4.3's static import-scan test | Decisión cerrada (O-6) |
| Single active path to Incidents Manager verified, from the agent's real entry point | §4.3 (entry point `app/routers/agent.py:query_agent` traced through the full module table) | §4.3's combined static-scan + dynamic (`get_incident_by_id` raises if called) test, green only after retirement | Decisión cerrada |
| Inventory filtering stays client-side in the LangGraph adapter; external MCP clients see the full unfiltered catalogue | `graph.py:query_tool_node`'s `_filter_products_client_side` (§4.1/§4.2) | §4.4's new positive/negative pair (`BRS-MED-001` matches, `BRS-BOG-001` et al. don't; a looser filter caps at `MAX_SEARCH_RESULTS=5`) | Decisión cerrada (O-8) |
| RAG-only and tool-required regression checks, same delivery as the cutover | `tests/pipelines/capture_rag_agent_traces.py --mcp`; new fixture `tool_question_mcp.json` | §4.4 | Decisión cerrada (O-6) |
| Exact pinned dependency versions (`fastmcp`, `mcpauth`, `langchain-mcp-adapters`) | `mcps/incidents-inventory-mcp/pyproject.toml`/`uv.lock` | `uv sync` succeeds, `uv.lock` committed with exact resolved versions | Decisión cerrada as a *process* (O-5) — exact numbers fixed only at implementation time, same as every other package in this monorepo |
| **A tool rejection (invalid_input, insufficient_scope) sets the real `CallToolResult.is_error` wire flag, not just a payload key of the same name** | `observability.py: dispatch()`'s invalid_input path; `server.py: _make_entrypoint()._entrypoint`'s insufficient-scope path — both now return `fastmcp.tools.ToolResult(..., is_error=True)` | §3.6 — `tests/test_protocol_error_flag.py` (real `uvicorn` + real TCP socket + `fastmcp.Client(transport="streamable_http")`, 3 cases); re-verified against the real Keycloak/backend/MCP-server stack with real tokens; confirmed one layer up that `langchain-mcp-adapters` surfaces it as `ToolMessage(status="error")` | Decisión cerrada |
| `mcp_client.acall_tool()` correctly reads a real `langchain-mcp-adapters` tool result (success or rejection), not just the mocked unit-test shape | `services/api/app/services/rag_agent/mcp_client.py: acall_tool()` — invokes via a `ToolCall`-shaped dict (not bare kwargs), reads `ToolMessage.status`/`.content`, translates a `status="error"` rejection into the `{"outcome": "error", ...}` vocabulary `graph.py` expects | §3.6 — found broken for **every** call (not only rejections) when verified against the real server, because the previous bare-kwargs invocation never returns a dict; fixed and re-verified against the real stack: valid listing → `outcome: "found"`; both rejections → `outcome: "error"`, no `KeyError` | Decisión cerrada (regression found and fixed this pass, not anticipated by the original design) |

**No design blockers remain after the fourth pass.** Every item that
was a "bloqueo de diseño" after the third pass (Goldfish's two NO-GO
findings) is now a closed decision above. The two environment-
prerequisite rows (bold, above) were *narrowed* by §3.5's real
validation pass — Keycloak, the service account, and the full MCP
server all work end to end against real infrastructure now — down to
one remaining, purely operational gap: running the identical, already-
proven flow from inside an actual GitHub Codespace with MCP
Playground's hosted UI in a browser, instead of this local machine. The
one deliberately-left-open identity question under O-3/O-7 (§2.3, §6)
remains open, as the user explicitly asked.

### 5.1 Implementation evidence (executed, this pass)

Every row above marked **Decisión cerrada** that has a code-level
acceptance test was actually implemented and run against the real,
pinned dependencies (not simulated or described hypothetically):

| Suite | Command | Result |
|---|---|---|
| MCP server — spike + tool contracts + auth/audit + `tools/list` schema (real `fastmcp.Client`, in-memory transport) + the `isError`-flag HTTP regression (real `uvicorn` socket, §3.6) | `mcps/incidents-inventory-mcp/.venv/bin/python -m pytest spike/ tests/ -q` | **18 passed** |
| `services/api` — full suite, including the rewritten `query_tool_node`/MCP-client tests, `filter_products()` tests, and the single-active-path entry-point test | `services/api/.venv/bin/python -m pytest tests/ -q` | **389 passed** |
| Offline RAG-agent evaluations (frozen fixtures, unaffected by the transport change) | `services/api/.venv/bin/python -m pytest tests/pipelines/test_rag_agent_evaluations.py -q` | **21 passed** |

Specifically executed, not merely described:
- The sixth-pass spike (`spike/spike_test.py`) against real
  `fastmcp==4.1.8` installed from PyPI, confirming `tools/list`
  publishes the explicit strict schema and an invalid payload still
  reaches the dispatch wrapper — **and surfaced one refinement the
  design text didn't anticipate**: `Tool.from_function()`/`@mcp.tool()`
  reject any `**kwargs`/raw-`dict` handler outright
  (`ValueError: "Functions with **kwargs are not supported as tools"`),
  so tool registration constructs `fastmcp.tools.function_tool.
  FunctionTool(...)` directly rather than overriding a
  `from_function()`-built `Tool` via `.model_copy()`. §2.5 above
  reflects this corrected mechanism.
- All 5 tools (`create_incident`, `update_incident_fields`,
  `update_incident_status`, `query_incident`,
  `list_inventory_products`) against mocked `backend_client`, confirming
  the real REST contracts (`tests/test_tools_unit.py`), plus a real
  `fastmcp.Client` `tools/list` call confirming the published schemas
  (`tests/test_tools_list_schema.py`).
- Scope-check and schema-validation rejection logging, exactly once
  each, with zero backend calls for the inventory write-rejection case
  (`tests/test_auth_and_audit.py`) — using a real `mcpauth.types.AuthInfo`
  object constructed as mcpauth's own middleware would populate it post-
  verification (see the suite's module docstring for exactly what this
  does and does not substitute for a live OIDC provider).
- The LangGraph migration: `query_tool_node` now calls
  `app.services.rag_agent.mcp_client.call_tool()` exclusively;
  `tools/incident_ticket.py`/`tools/inventory.py` were stripped down to
  their pydantic `*Args` contracts only (`TicketQueryArgs`,
  `InventoryQueryArgs` + the new `filter_products()`), with every
  in-process DB-calling function removed. The AST-based single-path
  scan and its dynamic counterpart
  (`test_agent_entrypoint_never_reaches_incidents_manager_by_import`,
  `test_agent_entrypoint_reaches_incidents_manager_only_via_mcp_client`)
  both pass, confirming `app.services.incidents` is unreachable from
  `app.routers.agent` → `app.services.rag_agent.graph`, and that a
  RAG-only run never calls the MCP client at all.

**What this evidence does NOT cover (Playground, per the two
environment-prerequisite rows above):** no Keycloak instance and no
provisioned backend service account exist in any environment yet, so
§3's actual Playground session (`tools/list`/`tools/call` over real
HTTP with a real OAuth bearer token against this server, started in a
GitHub Codespace with its port forwarded) has not been run. The
concrete next step to unblock it: (1) add a `keycloak` service to
`docker-compose.yml`, start it, create a realm/client, and confirm its
forwarded Codespaces port issues a token — only then does O-1 move from
"environment pending" to "done"; (2) run a one-time
`seed_mcp_service_account.py` against the real backend to create the
account `backend_client.py` logs in as — only then does O-7 move from
"environment pending" to "done." Everything in this server and in the
agent migration that does NOT require a reachable OIDC provider or a
live backend has been implemented and is green, per the table above.

---

## Resolución de la revisión Goldfish (third pass)

The Elephant–Goldfish review returned NO-GO with 5 findings. This pass
resolves all 5:

| Goldfish finding | Resolved in |
|---|---|
| 1 — the real `GET /api/v1/inventory/products` accepts no filter query params, but the spec's tool assumed it did | §0.2 (re-verified), §1.6 (tool rewritten as an argument-free listing tool), §4.1/§4.2 (client-side filtering added to `query_tool_node` to avoid losing existing filtering behavior) |
| 2 — "confirm via the backend's request log that no write call occurred" has no such log to check | §2.6 (new) — the proof is now a spy/mock assertion in an automated test; §3.4 test #7 narrowed to recording the visible error only |
| 3 — seeded product category stated as `Other`, actually `Meat` | §0.2 (corrected, cites `seed_inventory.py:61`) |
| 4 — the MCP server's own backend service account was treated as settled fact, not flagged | O-7 below (new) |
| 5 — the "single active path" AST scan covered only `rag_agent/`, narrower than the claim | §4.3 (rewritten: explicit entry point, a table of every module actually inspected including `app/routers/agent.py` itself, and a new dynamic check that raises if the old functions are ever called, not just a static import scan) |

---

## 6. Decisiones pendientes de confirmación / Open decisions

**Updated in the fourth pass:** the user closed O-1 through O-8 for
the first version (each marked CLOSED below, with what was decided).
What remains genuinely open is narrower than before: (a) one
deliberately-unresolved identity question (per-end-user OAuth
delegation, under O-3), and (b) two environment-prerequisite items
that block *running* §3's Playground session in any given environment
without requiring any further design choice (Keycloak-in-Codespaces
under O-1, the service account's actual provisioning under O-7) — both
are called out again in §5's three-category table above.

- **O-1 — OAuth 2.1/OIDC provider — CLOSED for the first version.**
  Re-confirmed in the fourth pass: a repo-wide grep for
  `oauth|oidc|keycloak|auth0` across `services/api/app/`,
  `services/api/pyproject.toml`, `services/api/requirements.txt`, and
  `docker-compose.yml` returns nothing — there is no existing
  OAuth/OIDC provider anywhere in this repository, and §0.4's HS256
  scheme is not OIDC-compatible (no issuer/audience/JWKS). The decision
  (per the user, fourth pass): reuse an existing provider if one were
  compatible with MCP Auth — since none exists, **Keycloak stands as
  the first-version choice**, added as one more `docker-compose.yml`
  service (same `127.0.0.1`-bound, no-extra-auth local-dev pattern
  already used for `redis`/`qdrant`/`flower`), one realm (`brasaland`),
  two clients (`incidents-inventory-mcp` as the protected
  resource/audience, `langgraph-agent` as a confidential
  `client_credentials` client). **Still explicitly open:** whether
  Keycloak can actually be deployed and reached from inside a GitHub
  Codespace for §3's Playground session — a second forwarded port
  (Keycloak's own HTTP port, alongside the MCP server's `8800`, §3.2),
  enough Codespace compute/memory for a second JVM-backed service
  alongside `qdrant`/`redis`/the API itself, and a persistent realm
  config that survives a Codespace rebuild (a `docker-compose.yml`
  volume, or a committed realm-export JSON imported on startup) all
  need confirming before the first real Playground run — this is an
  environment-readiness item, not a design choice, and is tracked in
  the environment-prerequisites column of §5 below.
- **O-2 — `create_incident`'s input schema — CLOSED for the first
  version.** Re-verified in the fourth pass (§1.2): the real
  `IncidentCreate` schema (`schemas.py:89–113`) exposes every
  `IncidentFields` field including `status` (defaulted to `open`, but
  technically settable) and `satisfaction_score` (previously missing
  from this tool's schema — restored in §1.2). Decision (per the user):
  expose every real business field the contract allows, respecting
  real required/optional-with-default status, **except `status`**,
  which stays reserved exclusively for `update_incident_status`/
  `PATCH /api/v1/incidents/{id}/status`. This narrows only this new
  tool's input schema, not the REST endpoint itself — closed, no longer
  open.
- **O-3 — Service-level OAuth token for the LangGraph agent — CLOSED
  for the first version; end-user identity explicitly left open.** See
  §2.3's rewritten text: the agent ships with one shared
  `client_credentials` token (service-level, not per end user) for v1.
  Per-end-user delegation (RFC 8693 token exchange, carrying the
  existing HS256-JWT identity into an OAuth claim, plus an actual
  authorization model on the Incident/Inventory Manager side to check
  it against) is **deliberately left unresolved** — not rejected, just
  out of scope for this spec, since neither the claim-carrying
  mechanism nor anything to authorize against it exists in the backend
  today (§0.1/§0.2 confirm no per-ticket/per-product ownership check of
  any kind exists).
- **O-4 — One MCP server, scoped per operation — CLOSED.** Confirmed:
  a single `incidents-inventory-mcp` package (§1.1) exposing both tool
  families, each individually gated by its own `required_scopes`
  (§2.2's four-scope table: `incidents:read`, `incidents:write`,
  `incidents:status`, `inventory:read` — unchanged from the second
  pass). `mcps/README.md`'s "one server per subfolder" wording is
  satisfied by treating "Incidents & Inventory tooling for the
  LangGraph agent" as one coherent server, not by splitting into two
  servers with overlapping deployment/auth setup for no behavioral
  gain. No longer open.
- **O-5 — Package versions — CLOSED as a process, not as fixed
  numbers.** This environment still has no verified network access to
  check current PyPI versions for `fastmcp`, `mcpauth`, and
  `langchain-mcp-adapters` — that fact doesn't change. What's now
  closed is the *process*: following this repo's own existing
  convention (`services/api/pyproject.toml` pins exact versions, e.g.
  `fastapi==0.115.12`, `pydantic==2.11.3` — re-confirmed in the fourth
  pass), `mcps/incidents-inventory-mcp/pyproject.toml` pins exact,
  confirmed-compatible versions **at implementation time**, and the
  versions actually used are then fixed in that package's own
  `uv.lock` — the same pin-and-lock discipline already used everywhere
  else in this monorepo, not a looser range. No further decision is
  needed from the user here; only the implementation step itself
  resolves the exact numbers.
- **O-6 — Single-cutover delivery — CLOSED.** Confirmed: MCP becomes
  the only active path from LangGraph to Incidents Manager within the
  same change that introduces it — `tools/incident_ticket.py`/
  `tools/inventory.py` are deleted (§4.1), not flagged or staged, in
  that same delivery, and §4.3's combined static-scan + dynamic
  "old functions raise if called" test, plus §4.4's RAG-only and
  tool-required regression checks, all land and pass in that same
  delivery — not a follow-up. No feature flag, no side-by-side
  production comparison window.
- **O-7 — The MCP server's own backend service account — CLOSED: use
  one for the demo.** Per the user (fourth pass): a dedicated internal
  service account is the chosen design, not an open "whether." Nothing
  like it exists in the repository today — the only precedent,
  `seed_users.py`, seeds human accounts, not a machine-to-machine one —
  so the four points below are now the **settled design**, documented
  as the decision itself (re-verified against the real role model in
  this pass), not a list of alternatives awaiting a choice:
  1. **Who provisions it** — a new
     `seed_mcp_service_account.py` script, run once per environment,
     mirroring `seed_users.py`'s own pattern (creates one row via
     `app.services.users`, not a hand-written DB insert).
  2. **What role/permissions it needs** — re-verified again in this
     pass (`app/core/deps.py`, `app/models/user.py:16-25`): every
     endpoint this server calls (§1.2–§1.6) only requires
     `require_any_user`, satisfied by `UserRole.USER` ("user"), the
     least-privileged real role — it does **not** need `staff`
     (`admin`/`manager`). Settled: provision it with `role="user"`.
  3. **How its credentials are delivered** — two new environment
     variables on the MCP server's own `.env`/`.env.example`
     (`MCP_BACKEND_SERVICE_EMAIL`, `MCP_BACKEND_SERVICE_PASSWORD`),
     following this repo's existing convention of plain env-var
     secrets (`.env.example`'s own style) rather than introducing a
     secrets manager nothing else here uses. This remains the
     least-secure of the plausible options and should be revisited
     before any non-demo deployment, but is the settled choice for the
     first version/demo scope this pass is closing.
  4. **How its JWT is obtained/renewed** — the login-once-and-refresh-
     before-expiry pattern already sketched in §1.1
     (`POST /api/v1/auth/login` at MCP server startup, refresh before
     `ACCESS_TOKEN_EXPIRE_MINUTES`, default 30 per `config.py:28`,
     elapses) — re-login on any `401` from the backend as a fallback,
     not a scheduled-only refresh.

  **This is a design decision, not an environment-readiness item** —
  but *executing* against it is: the account must actually be
  provisioned (point 1 run once in a given environment) before any
  §3.4 Playground test or §4.4 regression check that calls the real
  backend can run for real. That operational dependency is tracked
  explicitly in §5's environment-prerequisites column below, separate
  from this now-closed design decision.

  **See also** the attribution contradiction flagged in §2.3: this
  account answers "how does the MCP server authenticate to the
  backend," but does **not**, on its own, make incident records show
  "created by the service account" — the backend persists no actor
  field at all today (§2.3's worked example).
- **O-8 — Client-side inventory filtering — CLOSED.** Confirmed by the
  user (fourth pass): `list_inventory_products` stays argument-free
  (§1.6) and always calls the real `GET /api/v1/inventory/products` as-
  is, returning the full catalogue to whichever client called it. The
  `sku`/`name`/`category`/`country`/`city` criteria the router already
  builds (`InventoryQueryArgs`-shaped, via `question_router.classify()`)
  are applied **only inside the LangGraph agent's own MCP-adapter layer**
  (`query_tool_node`, §4.1/§4.2's `_filter_products_client_side` helper)
  — never server-side, never as a change to the real REST endpoint.
  **External MCP clients (Playground, or any MCP client other than this
  specific LangGraph agent) always receive the full, unfiltered
  listing** — the filtering described in §4.1 is a LangGraph-agent-side
  convenience over a generic MCP tool, not a property of the tool
  itself; §3.4 test #6 (Playground) and §1.6's "valid listing" case
  both exercise the tool exactly as any external client would see it,
  unfiltered, by design. §4.4's regression check (below) is extended
  with the required explicit positive/negative pair.
