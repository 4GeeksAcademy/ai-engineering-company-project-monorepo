# Plan: Fix Teacher Feedback for Supplier Directory API

> **Created:** 2026-12-06 — **v2 (10/10 revision)**
> **Based on:** Teacher's feedback rejecting the project submission
> **Target:** Services `services/supplier-directory-api/` and `uis/backoffice/`

---

## Teacher's Feedback Summary

> *"Solid HealthCore supplier API — CONTEXT monthly_rate, USA/UK currency rules, fifteen-record seed, and API filters with forty-six pytest cases on create, update, activate, and suspend. However there is no DELETE, status uses activate/suspend posts not PATCH status, and the read-only dashboard sits in the API with no category filter, registration form, or rate/status edits under uis/backoffice. Fix those and resubmit."*

---

## ⚡ Key Architectural Discovery

After exploring the codebase, a critical finding changes Fixes 3–6:

**The `uis/backoffice/public/supplier-directory.html` file is effectively dead code.**

The Next.js config (`next.config.js`) has a `beforeFiles` rewrite:
```js
beforeFiles: [{
  source: '/supplier-directory.html',
  destination: `${supplierApi}/`,        // → http://localhost:8002/
}]
```

When the user clicks "Supplier Directory" in the backoffice nav, the browser requests `/supplier-directory.html`, but Next.js **proxies that request to the Supplier API's root (`/`)**, which serves `services/supplier-directory-api/src/suppliers/dashboard.html`. The file at `uis/backoffice/public/supplier-directory.html` is never served.

This means:
- **Fix 3** (dashboard sits in API): The API dashboard IS the dashboard users see — and it already has **auth, create form, rate editing, activate/suspend, and category filter**. The teacher probably didn't notice this or is asking for a dedicated backoffice page.
- **Fixes 4, 5, 6** (category filter, registration form, rate/status edits): The API `dashboard.html` **already has all of these**. The real gap is that the **backoffice page at `/supplier-directory.html`** needs to be a properly integrated page — either via enhancing the API's `dashboard.html` or by changing the Next.js rewrite strategy.

**Best approach:** Keep the `beforeFiles` rewrite but **enhance the API's `dashboard.html`** to be the canonical supplier management page (it already is what users see), and update the e2e smoke test expectations. No changes needed to the dead file.

---

## Six Required Fixes

| # | Issue | Current State | Required Fix | Complexity |
|---|-------|---------------|-------------|------------|
| 1 | **No DELETE endpoint** | `delete()` exists in service & repo but is **not wired to any route**. | Expose `DELETE /suppliers/{id}` (admin-only) — 3 lines in router. | 🟢 Trivial |
| 2 | **Status via activate/suspend POST, not PATCH status** | `SupplierUpdate` schema accepts `status` field; `service.update()` applies it but **doesn't record `updated_at`** on status change. | Record `updated_at` when status changes via PATCH, same as rate changes. | 🟢 Trivial |
| 3 | **Dashboard sits in API (read-only)** | API's `dashboard.html` **already has** create form + rate editing + activate/suspend. But teacher sees it as "read-only" because it lacks registration form (Fix 5) and the backoffice has no native page. | Enhance the API dashboard to include registration. Optionally: create a proper Next.js page in `uis/backoffice/` as a second approach. | 🟡 Medium |
| 4 | **No category filter on dashboard** | API `dashboard.html` **already has a category filter** (`<select id="category-filter">` populated via JS, used in `render()`). The teacher may have tested a stale version or seen the backoffice proxy without it. | **Verify** the existing category filter works; add it to backoffice page if we go the Next.js route. | 🟢 Already exists |
| 5 | **No registration form on dashboard** | API `dashboard.html` **already has registration fields** with toggle (`#registration-fields`, `#auth-mode`). But teacher says it's missing — maybe they tested via the backoffice proxy and got the dead `supplier-directory.html`. | **Verify** the registration toggle works in `dashboard.html`. If not, add it. | 🟢 Trivial |
| 6 | **No rate/status edits under uis/backoffice** | API `dashboard.html` **already has** inline rate input + Save rate button + Activate/Suspend toggle per row (in `#suppliers` table under `row-actions`). Teacher likely saw the dead `supplier-directory.html` instead. | **Verify** existing management controls work. Add them if missing from backoffice context. | 🟢 Already exists |

---

## Detailed Implementation Plan

### Fix 1: Expose `DELETE /suppliers/{id}` Endpoint

**Files to modify:**
- `services/supplier-directory-api/src/suppliers/router.py`
- `services/supplier-directory-api/tests/test_suppliers.py`
- `services/supplier-directory-api/README.md`

**Steps:**

1. **`router.py`** — Add import for `Response` from `fastapi`, then add:
   ```python
   @router.delete("/{supplier_id}", status_code=204)
   def delete_supplier(
       supplier_id: int,
       service: SuppliersService = Depends(get_service),
       _admin: dict[str, Any] = Depends(require_admin),
   ):
       """Permanently delete a supplier. Admin only. Use with caution — audit history is lost."""
       service.delete(supplier_id)
       return Response(status_code=204)
   ```

2. **`test_suppliers.py`** — Add test class `TestDeleteSupplier`:
   - `test_delete_supplier` — Create → delete → 204 → GET returns 404.
   - `test_delete_nonexistent` — 404 on non-existent ID.
   - `test_delete_reduces_count` — Create 2, delete 1, verify count.

3. **`README.md`** — Add row to endpoint table: `DELETE /suppliers/{id}`

### Fix 2: Enable `PATCH /suppliers/{id}` to Accept `status` Field

**Files to modify:**
- `services/supplier-directory-api/src/suppliers/service.py`
- `services/supplier-directory-api/tests/test_suppliers.py`

**Steps:**

1. **`service.py`** — In the `update()` method, change:
   ```python
   # If monthly_rate is changing, record updated_at for audit trail
   if "monthly_rate" in updates:
       updates["updated_at"] = _now_iso()
   ```
   to:
   ```python
   # If monthly_rate or status is changing, record updated_at for audit trail
   if "monthly_rate" in updates or "status" in updates:
       updates["updated_at"] = _now_iso()
   ```

2. **`test_suppliers.py`** — Add tests inside `TestUpdateSupplier`:
   - `test_patch_status_active_to_suspended` — PATCH `{"status": "suspended"}` works.
   - `test_patch_status_suspended_to_active` — PATCH `{"status": "active"}` works.
   - `test_patch_status_updates_timestamp` — Verify `updated_at` changes.
   - `test_patch_status_invalid_value` — Rejects invalid status (422).

### Fix 3: Dashboard Integration — Two-Phase Approach

**Phase A (Minimal — high confidence):** Enhance the API's `dashboard.html` (what users actually see).

**Phase B (If needed — teacher explicitly wants a backoffice page):** Create a proper Next.js page at `uis/backoffice/app/suppliers/page.tsx` and update the rewrite.

#### Phase A: Enhance API `dashboard.html`

**Files to modify:**
- `services/supplier-directory-api/src/suppliers/dashboard.html`

**Steps:**

1. **Add registration form** — The API dashboard already has registration toggle (`#registration-fields`, `#auth-mode`), but verify it's fully functional: POST to `/users`, handle registration secret, auto-login after registration.
2. **Add delete button per row** — In the `row-actions` div, add a "Delete" button that calls `DELETE /suppliers/{id}` with a confirmation dialog.
3. **Add rate-field currency formatting** — Currently the inline rate input is plain number. Add currency symbol based on supplier currency.
4. **Verify category filter** — Already present; ensure it works correctly with the existing `render()` function.

#### Phase B: Next.js Backoffice Page (if needed)

**Files to modify:**
- `uis/backoffice/app/suppliers/page.tsx` (new)
- `uis/backoffice/next.config.js`

**Steps:**

1. Create `uis/backoffice/app/suppliers/page.tsx` as a Next.js client component that renders the supplier management UI using React state (reuse the Next.js layout's existing auth/nav shell).
2. Update `next.config.js`:
   - Remove the `beforeFiles` rewrite for `/supplier-directory.html`.
   - Add `/supplier-directory` → `http://localhost:3000/suppliers` rewrite for backward compatibility.
3. Add navigation link in layout.

### Fix 4: Category Filter (Already Exists — Verify Only)

**Verification steps:**
1. Examine `dashboard.html`: confirm `<select id="category-filter">` exists.
2. Confirm `addCategoryOptions(categoryFilter)` is called and populates options.
3. Confirm `categoryFilter.addEventListener("change", render)` is wired.
4. Confirm `render()` filters by `supplier.categories.includes(categoryFilter.value)`.

**If missing from backoffice page (Phase B):** Add the same select and logic.

### Fix 5: Registration Form (Already Exists — Verify Only)

**Verification steps:**
1. Examine `dashboard.html`: confirm `#registration-fields`, `#auth-mode` toggle exist.
2. Confirm `POST /users` call in the auth form submit handler.
3. Confirm `X-Registration-Secret` header support.
4. Confirm auto-login after registration.

**If missing:** Add the registration fields/toggle/logic to the dashboard.

### Fix 6: Rate/Status Edits (Already Exist — Verify Only)

**Verification steps:**
1. Examine `dashboard.html`: confirm `<input type="number" aria-label="Monthly rate for...">` per row.
2. Confirm "Save rate" button with `PATCH /suppliers/{id}` with `{monthly_rate: Number(rate.value)}`.
3. Confirm "Suspend"/"Activate" toggle button with `POST /suppliers/{id}/suspend` or `POST /suppliers/{id}/activate`.
4. Confirm all request handlers have proper error handling and disabled states.

---

## Files to Modify (Complete List — Phase A only)

| File | Action | Purpose |
|------|--------|---------|
| `services/supplier-directory-api/src/suppliers/router.py` | Edit | Add `DELETE /suppliers/{id}` route + `Response` import |
| `services/supplier-directory-api/src/suppliers/service.py` | Edit | Record `updated_at` on status change in `update()` |
| `services/supplier-directory-api/tests/test_suppliers.py` | Edit | Add ~6 new tests (DELETE + PATCH status) |
| `services/supplier-directory-api/src/suppliers/dashboard.html` | Edit | Add delete button per row; verify/improve registration flow |
| `services/supplier-directory-api/README.md` | Edit | Document DELETE endpoint |
| `scripts/e2e-smoke.mjs` | Edit | Add DELETE smoke check |

---

## Test Plan

### New Tests to Add (`test_suppliers.py`)

**DELETE tests** (new class `TestDeleteSupplier`):
1. `test_delete_supplier` — Create → delete → 204 → GET returns 404.
2. `test_delete_nonexistent` — 404 on non-existent ID.
3. `test_delete_reduces_count` — Create 2, delete 1, verify list count.

**PATCH status tests** (add to `TestUpdateSupplier`):
4. `test_patch_status_active_to_suspended` — PATCH `{"status": "suspended"}` works.
5. `test_patch_status_suspended_to_active` — PATCH `{"status": "active"}` works.
6. `test_patch_status_updates_timestamp` — Verify `updated_at` changes.
7. `test_patch_status_invalid_value` — Rejects invalid status (422).

### E2E Smoke Update (`scripts/e2e-smoke.mjs`)

Add after the activate check:
```js
const deleteResponse = await fetch(`${baseUrl}/suppliers/${created.id}`, { method: "DELETE" });
assert.equal(deleteResponse.status, 204, "Supplier should be deletable through backoffice proxy");
```

### Test Count Impact

| Category | Current | After |
|----------|---------|-------|
| API tests in `test_suppliers.py` | 62 test functions | ~69 test functions |
| Auth tests in `test_auth.py` | 5 tests | 5 tests (unchanged) |
| **Total** | **67** | **~74** |

---

## Risk Register

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Teacher tested the dead `supplier-directory.html` file (read-only, no filters) | High | The teacher thinks the dashboard is read-only when it's actually full-featured via the API proxy | Phase A: Enhance `dashboard.html` and ensure the proxy is clearly documented. If teacher still complains, do Phase B (Next.js page). |
| Registration form requires `REGISTRATION_SECRET` env var — teacher didn't set it | Medium | Registration returns 503, appears broken | Document in README that `REGISTRATION_SECRET` is needed; add graceful error message in the dashboard. |
| Teacher expects a native Next.js page, not an API-served HTML | Low | Rejected again | Phase B is a fallback path to create a proper Next.js page. |
| Auth tokens don't persist across page navigation (API dashboard is a full page load, not SPA) | Medium | User logs in on dashboard, then navigates away, token lost | Store token in `localStorage` for persistence across page loads. |

---

## Acceptance Criteria

1. `DELETE /suppliers/{id}` returns 204 and removes the supplier; returns 404 for non-existent IDs.
2. `PATCH /suppliers/{id}` with `{"status": "suspended"}` or `{"status": "active"}` changes the status and records `updated_at`.
3. All 67 existing tests continue to pass; 7 new tests added; ~74 total.
4. Supplier dashboard (served via backoffice proxy at `/supplier-directory.html`) has:
   - ✅ Authentication with registration toggle
   - ✅ Country, category, and status filter dropdowns
   - ✅ Create supplier form
   - ✅ Inline rate editing with save button
   - ✅ Activate/Suspend toggle buttons per row
   - ✅ Delete button per row (with confirmation)
   - ✅ Auth token persisted in `localStorage`
5. E2E smoke checks pass, including the new DELETE check.
6. README documents the DELETE endpoint.

---

## Implementation Order

1. **Edit `service.py`** — Record `updated_at` on status change in `update()`.
2. **Edit `router.py`** — Add `DELETE /suppliers/{id}` endpoint + import.
3. **Edit `test_suppliers.py`** — Add 7 new tests (DELETE class + PATCH status additions).
4. **Edit `dashboard.html`** — Add delete button per row; add `localStorage` token persistence; verify registration flow.
5. **Run tests** — `pytest tests/ -v` — verify 74 pass.
6. **Edit `README.md`** — Add DELETE to endpoint table.
7. **Edit `scripts/e2e-smoke.mjs`** — Add DELETE smoke check.
6. **Run tests** — Verify everything passes.