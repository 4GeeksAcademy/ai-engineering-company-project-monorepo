# AUTH-02 — Authentication Flows and Protected Views in the Frontend

> **Created:** 2026-12-10
> **Branch:** `feature/public-website-react-migration` (current)
> **Target branch:** `main`
> **Based on:** `Connecting the Lock_Implementation_Plan_With_Evaluation_Checklist.md`

---

## 1. Current State Assessment

### Already Implemented ✅ — Public Website (`uis/public-website/`)

The React-based public website already has a complete AUTH-02 implementation:

| Component | File | Status |
|-----------|------|--------|
| Token utilities | `lib/auth.ts` | ✅ `saveToken()`, `getToken()`, `removeToken()`, `hasToken()` |
| Centralized API client | `lib/apiClient.ts` | ✅ Auto `Authorization` header, 401 handling, public request support |
| Auth context | `context/AuthContext.tsx` | ✅ `AuthProvider` + `useAuth()` with `login()`, `logout()`, `refreshUser()`, `register()` |
| Route guard | `components/AuthGuard.tsx` | ✅ Redirects to `/login` when unauthenticated |
| Login page | `app/(public)/login/page.tsx` | ✅ Email/password form, error display |
| Register page | `app/(public)/register/page.tsx` | ✅ Email/password/name/phone/address + invitation code |
| Dashboard | `app/(protected)/dashboard/page.tsx` | ✅ Shows user info, logout button |
| Profile management | `app/(protected)/account/profile/page.tsx` | ✅ GET `/auth/me`, PUT `/profiles/me` |
| Protected layout | `app/(protected)/layout.tsx` | ✅ Wraps `AuthProvider(restoreSession)` + `AuthGuard` |
| Public layout | `app/(public)/layout.tsx` | ✅ Wraps `AuthProvider` (no guard, no session restore) |

### Needs Implementation 🚧 — Backoffice (`uis/backoffice/`)

The backoffice app has **per-page inline authentication** that needs to be refactored:

| Page | Current Auth Approach | Issue |
|------|----------------------|-------|
| `/incidents` | Inline `POST /auth/login` via form-urlencoded, manual `Authorization` header, per-page token in local state | No centralized auth; no token persistence across pages |
| `/suppliers` | Inline `POST /auth/login` via JSON, manual `Authorization` header, `localStorage("supplier_token")` | Duplicated logic; no centralized 401 handling; no auth guard |
| `/talent-pipeline-tracker` | No auth (uses public 4Geeks API) | May not need auth — uses external service |
| `/backoffice` (landing) | No auth | Public landing — needs assessment |

The backoffice stores tokens in a **different localStorage key** (`supplier_token`) than the public website (`healthcore_token`). The backoffice also has its own inline auth screen on each page rather than a dedicated `/login` route.

### Not Applicable 🔇 — Talent Pipeline Tracker (`uis/talent-pipeline-tracker/`)

This is a standalone Next.js app that talks to the external 4Geeks Talent Tracker API (a public API). It does **not** consume HealthCore's internal APIs. **No authentication changes needed** for this app.

### Must Remain Unaffected 🛡️ — Milestone 1 Static Website (root-level)

- `index.html`, `application.html`, `js/`, `styles.css`
- These are **static HTML/JS files** served as a simple website.
- They do **not** use Next.js, do **not** make API calls to protected backends.
- **No changes needed.** Must remain fully public.

---

## 2. Implementation Plan

### Phase 1: Branch & Setup

```bash
git switch main
git pull origin main
git switch -c feature/auth-frontend
```

> **Note:** We are currently on `feature/public-website-react-migration` which already has the public-website auth implemented. The approach will be:
> 1. Commit current public-website changes to `feature/public-website-react-migration`
> 2. Merge/squash into `main`
> 3. Create `feature/auth-frontend` from `main`
> 4. Implement backoffice auth changes

**Verification tasks:**
- [ ] Backend Supplier API is running (port 8002)
- [ ] Backend Incident API is running (port 8001)
- [ ] `POST /auth/login` returns `{ access_token, token_type }`
- [ ] `POST /users` with `X-Registration-Secret` header creates account
- [ ] `GET /auth/me` returns `{ id, email, role, profile }`
- [ ] `PUT /profiles/me` updates profile
- [ ] Both Next.js apps can reach the backend

### Phase 2: Audit Routes (Complete Inventory)

| Route | App | Protected? | Notes |
|-------|-----|-----------|-------|
| `/` | Public static site | ❌ Public | Milestone 1, no changes |
| `/application.html` | Public static site | ❌ Public | Enquiry form |
| `/login` | Public website (React) | ❌ Public | Already done |
| `/register` | Public website (React) | ❌ Public | Already done |
| `/dashboard` | Public website (React) | ✅ Protected | Already done |
| `/account/profile` | Public website (React) | ✅ Protected | Already done |
| `/` → redirect → `/backoffice` | Backoffice | ❌ Public | Landing/redirect |
| `/backoffice` | Backoffice | ❌ Public | Landing page with tool links |
| `/login` | Backoffice | ❌ Public | **NEED TO CREATE** |
| `/register` | Backoffice | ❌ Public | **NEED TO CREATE** |
| `/dashboard` | Backoffice | ✅ Protected | **NEED TO CREATE** |
| `/account/profile` | Backoffice | ✅ Protected | **NEED TO CREATE** |
| `/incidents` | Backoffice | ✅ Protected | **NEEDS REFACTOR** — remove inline auth |
| `/suppliers` | Backoffice | ✅ Protected | **NEEDS REFACTOR** — remove inline auth |
| `/talent-pipeline-tracker` | Backoffice | ✅ Protected | Wraps iframe/content to 4Geeks |
| `/talent-pipeline-tracker/candidates/[id]` | Backoffice | ✅ Protected | Candidate detail |
| `/candidates` | Talent Tracker (standalone) | ❌ N/A | Uses public external API |

### Phase 3: Create Shared Auth Utilities in Backoffice

#### 3.1 `uis/backoffice/lib/auth.ts`
Copy/adapt from public-website:
- `AUTH_TOKEN_KEY = 'healthcore_token'` (use same key for SSO)
- `saveToken(token)` — `localStorage.setItem`
- `getToken()` — `localStorage.getItem`
- `removeToken()` — `localStorage.removeItem`
- `hasToken()` — `!!localStorage.getItem`

#### 3.2 `uis/backoffice/lib/apiClient.ts`
Adapt from public-website:
- Reads `NEXT_PUBLIC_API_URL` or defaults to `http://localhost:8002`
- Automatically adds `Authorization: Bearer <token>` header
- On 401 response: removes token, redirects to `/login`
- Supports `publicRequest?: true` option for unauthenticated endpoints
- Provides `get()`, `post()`, `put()`, `delete()` methods
- Handles JSON error details (including array-of-issues format)

#### 3.3 `uis/backoffice/context/AuthContext.tsx`
Adapt from public-website:
- `user: { id, email, name, phone?, address? } | null`
- `isAuthenticated: boolean`
- `loading: boolean`
- `sessionError: string`
- `login(email, password)` — POST `/auth/login`, save token, fetch user
- `logout()` — remove token, clear state, redirect to `/login`
- `refreshUser()` — GET `/auth/me`
- `register(email, password, name, invitation, phone?, address?)` — POST `/users` then auto-login
- `AuthProvider` with `restoreSession` parameter
- On startup with `restoreSession`: check for existing token, if exists fetch user

#### 3.4 `uis/backoffice/components/AuthGuard.tsx`
Adapt from public-website:
- Check `isAuthenticated` from `useAuth()`
- If not authenticated and not loading → redirect to `/login`
- Show loading state during auth check
- Show session error if applicable
- Render children only when authenticated

### Phase 4: Login & Registration Screens (Backoffice)

#### 4.1 `uis/backoffice/app/(public)/login/page.tsx`
- Route: `/login`
- Fields: Email, Password
- Submit → `login(email, password)` → redirect to `/dashboard`
- Show error on failure
- Link to register page

#### 4.2 `uis/backoffice/app/(public)/register/page.tsx`
- Route: `/register`
- Fields: Email, Password, Name, Phone, Address, Invitation code
- Submit → `register(...)` → auto-login → redirect to `/dashboard`
- Show field validation errors

#### 4.3 `uis/backoffice/app/(public)/layout.tsx`
- Wraps `AuthProvider` (no guard, no session restore)
- Public pages don't need session restoration

### Phase 5: Protected Layout & Route Guard (Backoffice)

#### 5.1 `uis/backoffice/app/(protected)/layout.tsx`
- Wraps `AuthProvider(restoreSession={true})` + `AuthGuard`
- All pages inside `(protected)/` get automatic auth enforcement

#### 5.2 Move existing protected routes
- Move `incidents/`, `suppliers/`, `talent-pipeline-tracker/`, `backoffice/` under `(protected)/`
- Or: apply auth guard at the individual page level using a shared wrapper

> **Decision needed:** Should we restructure the folder hierarchy or add auth guards page-by-page?
> - **Option A (folder restructure):** Create `app/(protected)/` and move all protected pages there. Requires updating all internal links.
> - **Option B (page-level guard):** Keep current folder structure, add `AuthGuard` to each protected page individually. Less restructuring but more boilerplate.
> - **Recommended: Option B** — Less invasive; avoids breaking existing routes; can be done incrementally.

### Phase 6: Refactor Existing Pages (Backoffice)

#### 6.1 `/incidents/page.tsx` — Remove inline auth
- Remove inline `handleLogin`, `accessToken` state, `loginError`, `loginPending`
- Import `useAuth()` from `@/context/AuthContext`
- Use `getToken()` from `@/lib/auth` for the `Authorization` header
- Use `apiClient` for API calls instead of raw `authenticatedFetch`
- Keep the 401 handling but let it go through `apiClient` instead
- The sign-out button calls `logout()` from auth context
- The page is wrapped with `AuthGuard` at the layout or page level

#### 6.2 `/suppliers/page.tsx` — Remove inline auth
- Remove inline `handleLogin`, `isRegistering`, `accessToken` state, etc.
- Import `useAuth()` for login/logout
- Use `apiClient` instead of raw `apiRequest`
- The sign-out button calls `logout()`
- The page is wrapped with `AuthGuard`

#### 6.3 `/talent-pipeline-tracker/page.tsx` — Add auth guard
- This page uses an external API (4Geeks), so auth only protects the page itself
- Wrap with `AuthGuard` or place under `(protected)/`
- No API changes needed

### Phase 7: Dashboard & Profile (Backoffice)

#### 7.1 `uis/backoffice/app/(protected)/dashboard/page.tsx`
- Route: `/dashboard`
- Welcome message with user name
- Quick links to incidents, suppliers, talent pipeline
- Logout button
- Show user info (name, email)

#### 7.2 `uis/backoffice/app/(protected)/account/profile/page.tsx`
- Route: `/account/profile`
- Load profile via `GET /auth/me` (using `refreshUser()`)
- Display email (read-only), name, phone, address
- Update via `PUT /profiles/me`
- Show success/error messages
- Loading state during save

### Phase 8: Verify and Test

#### Testing Checklist

- [ ] Login works end-to-end (POST /auth/login → token → /dashboard)
- [ ] Invalid login shows error message
- [ ] Registration creates user + auto-login
- [ ] Registration with invalid invitation fails
- [ ] Profile loads data from GET /auth/me
- [ ] Profile update via PUT /profiles/me persists
- [ ] Token stored in localStorage after login/register
- [ ] No token → redirect to /login for protected routes
- [ ] Valid token → access granted
- [ ] Logout removes token, clears state, redirects to /login
- [ ] Expired/401 response clears session and redirects
- [ ] Milestone 1 static site still loads without auth
- [ ] Public website (React) still works with auth
- [ ] Talent Pipeline Tracker external API still works
- [ ] All backoffice tests pass
- [ ] TypeScript compilation passes (tsc --noEmit)
- [ ] Existing e2e smoke tests pass

### Phase 9: Commit Sequence

```bash
git add uis/backoffice/lib/auth.ts uis/backoffice/lib/apiClient.ts
git commit -m "feat: add auth token utilities and centralized API client to backoffice"

git add uis/backoffice/context/ uis/backoffice/components/AuthGuard.tsx
git commit -m "feat: add auth context and route guard to backoffice"

git add uis/backoffice/app/\(public\)/
git commit -m "feat: add login and registration screens to backoffice"

git add uis/backoffice/app/\(protected\)/layout.tsx uis/backoffice/app/\(protected\)/dashboard/ uis/backoffice/app/\(protected\)/account/
git commit -m "feat: add protected layout, dashboard, and profile management to backoffice"

git add uis/backoffice/app/incidents/ uis/backoffice/app/suppliers/
git commit -m "refactor: replace inline auth with centralized auth in incident and supplier pages"

git commit -m "feat: add logout and 401 handling"
```

### Phase 10: Pull Request

- Merge latest `main`
- Verify all tests pass
- Verify public website still works (both static and React)
- Write PR description listing all protected routes
- State that Milestone 1 static website was verified unaffected

---

## 3. Files to Create / Modify

### New Files (Backoffice)

| File | Purpose |
|------|---------|
| `uis/backoffice/lib/auth.ts` | Token utilities (saveToken, getToken, removeToken, hasToken) |
| `uis/backoffice/lib/apiClient.ts` | Centralized API client with Auth header + 401 handling |
| `uis/backoffice/context/AuthContext.tsx` | Auth context provider + useAuth hook |
| `uis/backoffice/components/AuthGuard.tsx` | Route guard component |
| `uis/backoffice/app/(public)/layout.tsx` | Layout for public pages (no auth guard) |
| `uis/backoffice/app/(public)/login/page.tsx` | Login page |
| `uis/backoffice/app/(public)/register/page.tsx` | Registration page |
| `uis/backoffice/app/(protected)/layout.tsx` | Layout for protected pages (with auth guard) |
| `uis/backoffice/app/(protected)/dashboard/page.tsx` | Dashboard page |
| `uis/backoffice/app/(protected)/account/profile/page.tsx` | Profile management page |

### Modified Files (Backoffice)

| File | Changes |
|------|---------|
| `uis/backoffice/app/incidents/page.tsx` | Remove inline auth, use centralized auth |
| `uis/backoffice/app/suppliers/page.tsx` | Remove inline auth, use centralized auth |
| `uis/backoffice/app/talent-pipeline-tracker/page.tsx` | Add auth guard (no API changes) |
| `uis/backoffice/app/backoffice/page.tsx` | May need auth guard or remain public |
| `uis/backoffice/next.config.js` | May need env var passthrough updates |
| `uis/backoffice/package.json` | May need dependency additions (none expected) |

### No Changes Needed

| File | Reason |
|------|--------|
| `index.html` | Milestone 1 static site — must remain public |
| `application.html` | Milestone 1 static site — must remain public |
| `uis/public-website/**` | Already implemented |
| `uis/talent-pipeline-tracker/**` | Uses external public API; no internal auth needed |
| `services/**` | Backend already has AUTH-01 implemented |
| `packages/**` | No auth-related changes needed |

---

## 4. Architecture Decisions

### 4.1 localStorage Key Alignment
- **Public website** uses key: `healthcore_token`
- **Backoffice** will use the **same key**: `healthcore_token`
- This enables token sharing if both apps run on the same domain
- Different localStorage key from the current `supplier_token` used by inline auth

### 4.2 Auth Provider Placement
- Backoffice currently has a **single root layout** at `app/layout.tsx`
- Adding an `AuthProvider` at the root would affect ALL pages (including public ones)
- **Solution:** Use the same pattern as public-website:
  - Root layout stays minimal (HTML structure, nav, footer)
  - `app/(public)/layout.tsx` — wraps `AuthProvider` without restore/guard
  - `app/(protected)/layout.tsx` — wraps `AuthProvider(restoreSession)` + `AuthGuard`

### 4.3 Refactoring Approach for Existing Pages
- **Not** restructuring the folder layout to avoid breaking existing routes
- Instead, wrap each protected page individually via its layout or a page-level wrapper
- Pages can remain at their current paths (`/incidents`, `/suppliers`, etc.)

### 4.4 API Client Base URL
- Backoffice `next.config.js` already has proxy rewrites for `/supplier-api/*` and `/api/*`
- The `apiClient` base URL should default to `''` (empty) so relative paths use the proxy
- Alternatively, use `NEXT_PUBLIC_API_URL` env var with fallback to the proxy
- **Recommendation:** Default to `''` so `/auth/login` goes through Next.js proxy, avoiding CORS issues

---

## 5. Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Breaking existing backoffice routes | High | Use Option B (page-level guards); don't restructure folders |
| Breaking the inline auth on incidents page during refactor | High | Implement new auth side-by-side, then remove old code in separate commit |
| Token key conflict between public website and backoffice | Low | Same key is intentional for SSO; both apps on different ports anyway |
| 4Geeks Talent Tracker API stops working | Low | No auth changes to that page; only adds guard for page access |
| CORS issues with API calls from backoffice | Medium | Use existing Next.js proxy (`/supplier-api/` prefix) to avoid CORS |
| TypeScript compilation errors | Medium | Verify with `tsc --noEmit` after each commit |

---

## 6. Verification Steps

### After Implementation
1. Run `cd uis/backoffice && tsc --noEmit` — must pass with zero errors
2. Run `cd uis/backoffice && npm run build` — must complete successfully
3. Run `cd uis/public-website && tsc --noEmit` — must pass (verify unchanged)
4. Run `cd /workspaces/ai-engineering-company-project-monorepo && npm test` — root tests pass
5. Run `node scripts/e2e-smoke.mjs` — smoke tests pass

### Manual Verification
1. Navigate to `/login` → login form displays → submit with valid creds → redirects to `/dashboard`
2. Navigate to `/incidents` without token → redirects to `/login`
3. Navigate to `/suppliers` without token → redirects to `/login`
4. Navigate to `/backoffice` → landing page loads without auth
5. Navigate to `index.html` → public website loads without auth
6. Login → visit `/account/profile` → data loads → edit → saves
7. Click logout → token removed → redirected to `/login`
8. After logout, try `/dashboard` → redirected to `/login`
