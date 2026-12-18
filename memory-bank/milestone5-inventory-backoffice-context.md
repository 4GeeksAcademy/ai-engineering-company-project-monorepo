# Milestone 5 — Inventory Backoffice Implementation

> **Status:** ✅ Completed (2026-12-18)
> **Backend:** Supplier Directory API (port 8002, inventory module)
> **Frontend:** Backoffice (`uis/backoffice/`)
> **Branch:** `feature/auth-relocation` (uncommitted at completion)

## Overview

Four authenticated, API-backed inventory views for managing medical supply stock at HealthCore clinics. Stock is computed server-side as `SUM(inbound) - SUM(outbound)`. The frontend provides product listings with stock indicators, inbound delivery recording, outbound consumption tracking with live stock validation, and a combined movement history view.

---

## Backend API Contract

All endpoints live under `services/supplier-directory-api/src/inventory/`:

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/inventory/products` | Public | List supplies with computed current_stock |
| GET | `/inventory/products/{id}` | Public | Single supply with computed current_stock |
| POST | `/inventory/orders/inbound` | Required | Record inbound shipment (quantity > 0) |
| POST | `/inventory/orders/outbound` | Required | Record outbound shipment (400 if insufficient stock) |
| GET | `/inventory/orders` | Public | History: `{ inbound: [...], outbound: [...], total: int }` |

### Key Schema Details

- **MedicalSupply**: `id`, `name`, `sku`, `description`, `category`, `unit`, `warehouse`, `unit_price`, `is_active`, `current_stock` (computed)
- **InboundShipment**: `medical_supply_id`, `quantity` (>0), `supplier_name`, `notes` → `user_uuid` tracked by backend
- **OutboundShipment**: `medical_supply_id`, `quantity` (>0), `destination_clinic`, `notes` → 400 if insufficient stock
- **Orders response**: `{ inbound: [...], outbound: [...], total: int }`
- **Error format**: `{ "detail": "message" }` (FastAPI-style) or `{ "detail": [...] }` (Pydantic validation array)

---

## Frontend Routes

All routes are protected by the existing `AuthProvider` + `AuthGuard` in `app/(protected)/layout.tsx`.

| Route | Page | Description |
|---|---|---|
| `/inventory/products` | `products/page.tsx` | Product table with stock level badges and action links |
| `/inventory/orders/inbound` | `orders/inbound/page.tsx` | Record a delivery from a supplier |
| `/inventory/orders/outbound` | `orders/outbound/page.tsx` | Record consumption at a clinic (with live stock check) |
| `/inventory/orders` | `orders/page.tsx` | Read-only combined movement history |

### Sub-navigation (layout.tsx)

Four tabs under `/inventory/`:
- **Medical Supplies** → `/inventory/products`
- **Receive Delivery** → `/inventory/orders/inbound`
- **Record Consumption** → `/inventory/orders/outbound`
- **Movement History** → `/inventory/orders`

---

## Files Created

### `uis/backoffice/types/inventory.ts`
TypeScript API contracts mirroring the FastAPI Pydantic schemas:
- `MedicalSupply` — id, name, sku, description, category, unit, warehouse, unit_price, is_active, current_stock
- `MedicalSupplyListResponse` — wrapped `{ items: MedicalSupply[] }`
- `InboundShipmentCreate` / `InboundShipmentResponse` — with supply name in response
- `OutboundShipmentCreate` / `OutboundShipmentResponse` — with supply & clinic name in response
- `OrderListResponse` — `{ inbound, outbound, total }`
- `OrderDisplayRow` — flattened combined row for history view: id, supply name, quantity, direction, created_at, user_uuid, supplier_name?, destination_clinic?, notes?
- `MovementDirection` — `"inbound" | "outbound"`

### `uis/backoffice/lib/inventory.ts`
API client module — all inventory API calls go through this:
- `getProducts()` — GET `/inventory-api/products`
- `getProductById(id)` — GET `/inventory-api/products/{id}`
- `getOrders()` — GET `/inventory-api/orders`
- `createInboundOrder(payload)` — POST `/inventory-api/orders/inbound`
- `createOutboundOrder(payload)` — POST `/inventory-api/orders/outbound`
- `normalizeOrders(data)` — flattens inbound/outbound into sorted `OrderDisplayRow[]`
- `InventoryApiError` — custom error class with status code extraction
- Uses `NEXT_PUBLIC_INVENTORY_API_URL || "/inventory-api"` as base URL
- 15s timeout via AbortController
- Handles 401, FastAPI validation arrays, network errors

### `uis/backoffice/components/inventory/AlertBanner.tsx`
Reusable alert with `role="alert"`:
- Props: `type` ("error"|"success"|"info"|"warning"), `message`, `onDismiss`
- Color scheme: error=red, success=emerald, info=blue, warning=amber
- Exports `InlineError` sub-component for inline form field errors

### `uis/backoffice/components/inventory/StockIndicator.tsx`
Stock level badge with both color and text labels:
- `0` → Red / "Out of Stock"
- `1–5` → Orange / "Critical"
- `6–20` → Amber / "Low"
- `21+` → Emerald / "Healthy"
- Uses `sr-only` text alongside the colored dot so color is not the only signal
- Exports `getStockLevel()` and `stockLevelLabel()` utilities

### `uis/backoffice/components/inventory/ProductPicker.tsx`
Supply name dropdown picker:
- Props: `products`, `selectedId`, `onChange`, `disabled`, `error`
- Uses `htmlFor`/`id` association for accessibility

### `uis/backoffice/app/(protected)/inventory/layout.tsx`
Inventory sub-navigation layout:
- 4 `NavLink` tabs styled as pill-shaped links
- Active route detection via `usePathname()`
- Auth inherited from parent `(protected)/layout.tsx`

### `uis/backoffice/app/(protected)/inventory/products/page.tsx`
**Route:** `/inventory/products`
**States:** Loading → Error/retry → Empty → Table
- Table columns: Supply Name, SKU, Category (pill badge), Unit, Stock (StockIndicator), Actions
- Actions: "Receive delivery" and "Record consumption" links pass `supplyId` as query param

### `uis/backoffice/app/(protected)/inventory/orders/inbound/page.tsx`
**Route:** `/inventory/orders/inbound`
**States:** Loading → Error → Form (idle/submitting/success/error)
- Pre-selected supply via `?supplyId=N` query param
- Fields: ProductPicker, Quantity (positive int), Supplier Name (optional), Notes (optional)
- On success: `AlertBanner` with success message + form reset
- On error: preserves user entries, displays banner

### `uis/backoffice/app/(protected)/inventory/orders/outbound/page.tsx`
**Route:** `/inventory/orders/outbound`
**Key features:**
- Fetches live stock via `getProductById()` on supply selection change
- `useRef` tracks `latestRequestId` to avoid stale results from rapid selection changes
- Displays current stock with StockIndicator
- Quantity field with inline oversell warning: red border + `InlineError` when qty > stock
- Destination Clinic: dropdown with 9 HealthCore clinics
- `canSubmit` disabled if exceeds stock, submitting, no clinic selected, or stock loading
- Backend 400 errors shown inline near quantity field when error contains "stock"

### `uis/backoffice/app/(protected)/inventory/orders/page.tsx`
**Route:** `/inventory/orders`
**States:** Loading → Error/retry → Empty → Table
- Uses `getOrders()` + `normalizeOrders()` to combine inbound/outbound into sorted rows
- Table columns: Supply, Quantity, Direction (color-coded badge), Date (formatted), Details (supplier/clinic/notes), Recorded by (truncated user_uuid)
- Sorted by `created_at` descending with `id` tie-breaker
- Read-only: no edit/delete UI

---

## Files Modified

### `uis/backoffice/next.config.js`
- Added `/inventory-api/:path*` → `${supplierApi}/inventory/:path*` proxy rule
- Added `NEXT_PUBLIC_INVENTORY_API_URL` env var
- Fixed comment indentation alignment

### `uis/backoffice/components/BackofficeNav.tsx`
- Added `/inventory/products` link with label "Inventory"

### `uis/backoffice/app/(protected)/backoffice/page.tsx`
- Added "Inventory Management" tool card (📦 emoji)
- Changed grid from `md:grid-cols-3` to `md:grid-cols-2 lg:grid-cols-4`

---

## Key Design Decisions

| Decision | Rationale |
|---|---|
| All API calls through `lib/inventory.ts` | No raw `fetch` in components; single point for error handling, timeout, auth header injection |
| `useRef` for stale request prevention | Rapid clinic/selection changes could return stale stock data; each request gets a monotonic ID |
| Inline oversell warning before submission | Instant feedback without waiting for a backend round-trip; backend still enforces 400 as safety net |
| StockIndicator uses text labels + color | Accessibility: screen readers get descriptive text, not just a color change |
| Products page action links pass `supplyId` as query param | Lets forms pre-select the supply when navigated from the products table |
| Combined history in `/inventory/orders` | Single scrollable view of all movements; direction badges make it scannable |

---

## Build Verification

- **Node.js** 24.24.0 installed and npm 11.11.0 installed via `sudo apk add nodejs npm` on Alpine Linux 3.23.8
- **npm dependencies** installed (103 packages)
- **Next.js 14.2.35 production build:** ✅ Compiled successfully — TypeScript, lint, and page generation all pass
- **19 static pages generated**, including all 4 inventory routes
- **Zero warnings, zero errors** from the build pipeline

## Implementation Checklist

- [x] Plan file created
- [x] Add `/inventory-api/` proxy rule in `next.config.js`
- [x] Create `types/inventory.ts`
- [x] Create `lib/inventory.ts` (API client)
- [x] Create 4 inventory pages (products, inbound, outbound, history)
- [x] Add inventory navigation links (nav + backoffice card + inventory sub-tabs)
- [x] Stock indicator with color + text labels
- [x] Outbound form: stock refresh on supply change, inline oversell warning, disabled submit
- [x] Backend 400 stock errors shown inline near quantity field
- [x] Loading / empty / error / retry states on all pages
- [x] Read-only history with direction badges, dates, user_uuid
- [x] Inbound form dropdown from live products
- [x] No raw fetch calls in components (all through `lib/inventory.ts`)
- [x] Auth handled by existing `AuthProvider` + `AuthGuard` (protected layout)
- [x] Build verification: `npm run build` passes (Next.js 14.2.35 production build)