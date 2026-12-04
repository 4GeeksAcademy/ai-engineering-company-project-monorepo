# HealthCore Digital — Authentication API Context

> **Feature:** AUTH-01 — Authentication and route protection
>
> **Status:** Planned; the requirements and design below are not yet
> implemented. This feature context complements the existing
> [milestone context](./CONTEXT.md) and
> [company briefing](./healthcore-BRIEFING.en.md).

## Objective

Protect HealthCore's APIs from unauthenticated access using stateless,
expiring JWT bearer tokens. Implement credential-only users and one-to-one
profiles in TinyDB, then apply authentication and the agreed access rules to
both existing FastAPI services.

HealthCore handles sensitive operational and healthcare information across
the US and UK. Authentication is one control, not a demonstration of HIPAA
or UK GDPR compliance.

## Current state

- [Supplier Directory API](./services/supplier-directory-api/) provides
  supplier management routes and persists supplier records in TinyDB.
- [Incident Analysis API](./services/incident-api/) analyzes uploaded or
  sample CSV data and exports the latest analysis. It currently stores that
  analysis in a single process-global cache, shared by callers.
- Both services run independently and currently expose their domain routes
  without authentication.
- The supplier dashboard and backoffice currently make requests without
  bearer tokens. Protecting the APIs will interrupt those calls until a later
  frontend authentication update.

## Scope and access decisions

| Area | Agreed behavior |
| --- | --- |
| Identity authority | The Supplier API owns TinyDB users and profiles and authenticates users for both services. |
| Registration | Accessible without a bearer token, but requires a configured invitation/registration secret. New accounts are USER only. |
| Login | Accessible without a bearer token; valid credentials return a signed, expiring JWT. |
| USER | Manage own credentials and profile; use authenticated supplier routes. |
| ADMIN | Manage user accounts and use authenticated supplier and incident analysis routes. |
| Incident analytics | All existing incident analysis, sample, and export routes are ADMIN-only. Isolate cached exports by the authenticated admin who created the analysis. |
| Public system routes | Health checks and supplier dashboard HTML may remain public, but must not return protected API data. |

Users must not be able to change their role through registration or
self-service updates. Configure the initial ADMIN through the deployment
environment; bootstrap must be idempotent and must not overwrite credentials
or silently promote an existing account. Never hard-code or log bootstrap
credentials, registration secrets, or JWT signing keys.

The shared registration secret is a coarse enrollment control, not proof of
employment or a substitute for provisioning and access review. Anyone who
obtains it can register and access supplier data as a USER. Assess secret
distribution, abuse prevention, auditing, transport security, and deployment
controls before using this design with sensitive data.

### Deferred work

Individual incident persistence and CRUD, user-facing incident views,
incident deletion, configurable system settings, and frontend token
integration are outside AUTH-01's agreed delivery. The desired future
USER/ADMIN permissions for those features do not imply that their routes or
data models already exist. Full role-based permissions on every other route
are not required by the supplied brief.

## Identity and authentication requirements

### Users and profiles

- Store users and profiles **only in TinyDB**, including after any future
  Supabase integration. Do not create user or profile tables in
  Supabase/SQLModel.
- User records contain credentials and necessary identity/authorization
  metadata, not display name or contact data. Store only bcrypt password
  hashes using `libpass[bcrypt]`; the library's import remains
  `from passlib.hash import bcrypt`.
- Profile records hold display name and contact data and have a one-to-one
  relationship with a user. Define creation, update, and deletion behavior so
  the relationship remains consistent; deleting a user must clean up the
  linked profile.
- Enforce normalized unique emails and prevent concurrent duplicate
  registrations within the supported deployment. Never return hashes or
  passwords in API responses or logs.
- Use a stable TinyDB user ID that is not reused after deletion. Carry that
  ID in the JWT and use the same value as `user_uuid` when inventory or
  other modules refer to the user.

### Tokens and service boundaries

- Use FastAPI `OAuth2PasswordBearer` and `python-jose`; the login endpoint
  accepts OAuth2-compatible form credentials and returns a bearer token.
- Sign tokens using a configured secret and an explicitly allowed algorithm;
  include the user ID as `sub` and an expiration with a configurable window.
  Do not use session- or cookie-based authentication.
- A reusable `get_current_user` dependency validates the token and resolves
  the current user. Missing, invalid, expired, or deleted-user credentials
  must be rejected with 401; authenticated callers without permission receive
  403. Do not disclose whether an email or password was incorrect at login.
- The Incident API must consult the Supplier API identity authority over a
  configured, authenticated, protected service connection to validate the
  token and obtain current account and role information. Never trust a
  client-supplied role. Deletion or role changes must take effect in both
  APIs without waiting for token expiration.
- Set explicit timeouts and fail closed when the identity authority cannot
  be reached. Surface the service failure distinctly rather than treating an
  outage as successful authentication or an invalid password.
- TinyDB is not a multi-process database. Only the identity authority owns
  its identity store; do not have both services or multiple worker processes
  open the same JSON file. Document the single-writer restriction, file
  permissions, durable storage, and backup requirements.

## Route protection

All authentication routes belong under `/auth`, user management under
`/users`, and profile management under `/profiles`. Exact CRUD endpoint
shapes and profile fields should be documented during implementation.

| Existing route group | Access after implementation |
| --- | --- |
| `GET /`, `GET /health` on Supplier API | Public dashboard HTML / health check; no protected data |
| `GET /` on Incident API | Public health metadata |
| `/suppliers` and `/suppliers/{id}` operations | Authenticated USER or ADMIN |
| `/api/incidents/analyze`, `/api/incidents/sample`, `/api/incidents/results/export` | ADMIN only |
| `/auth` login and secret-gated registration | No bearer token required |
| `/users`, `/profiles` | Self-service or ADMIN user management, as described above |

The incident analysis cache must be scoped by authenticated admin rather than
the current global latest result. Its in-memory lifetime and single-worker
limitations must be documented. Authentication should not change supplier
lifecycle rules or incident analysis calculations.

## Implementation roadmap

1. **Configuration and dependencies:** Add
   `python-jose[cryptography]` and `libpass[bcrypt]` with `uv`, plus any
   needed form-parsing and validation dependencies. Keep each affected
   service's dependency manifests and setup instructions consistent. Add
   safe environment examples for token signing, expiry, registration,
   bootstrap, identity authority URL, and service authentication.
2. **Identity data:** Implement TinyDB-backed users and profiles with stable
   IDs, bcrypt hashing, unique email handling, safe response schemas, and
   one-to-one lifecycle management.
3. **Authentication and authorization:** Implement login, registration,
   user CRUD, profile operations, current-user resolution, and USER/ADMIN
   checks. Authenticate and authorize service-to-service identity lookups;
   apply current account state on every protected request.
4. **Route integration:** Protect both domain routers and isolate incident
   result caches. Leave only explicitly public routes accessible without a
   token. Preserve existing domain behavior.
5. **Tests and documentation:** Add isolated tests and update service
   documentation with setup, endpoint access, failure behavior, operating
   limits, and the expected impact on existing frontends.

## Acceptance and verification

- Valid registration creates a USER and one linked profile; missing or
  incorrect registration secret cannot create an account. Duplicate emails
  are rejected without creating inconsistent records.
- Stored passwords are hashed; neither passwords nor hashes appear in
  responses. Password changes use hashing and updated credentials work.
- Login returns an expiring bearer JWT containing the TinyDB user ID.
  Incorrect credentials and missing, malformed, tampered, expired, or
  deleted-user tokens cannot access protected routes.
- USERs cannot view or modify another user's account or profile or promote
  themselves; ADMIN user management works. Role changes and deletions are
  reflected in both services.
- Every supplier route requires authentication; every existing incident
  route rejects USER and unauthenticated callers and permits ADMIN. Analysis
  exports are isolated between admins, and an unavailable identity
  authority never grants access.
- Existing supplier and incident behavior still passes with authenticated
  fixtures. Test storage must be temporary and isolated from developer data.
  Run the two services' tests separately: both use a top-level `src` package.
  Run configured lint and type checks where available.
- Document which routes are public or protected, configuration and bootstrap
  steps, service failure handling, TinyDB restrictions, and broken frontend
  flows until token integration is delivered.

The supplied course README includes empty bullet lists in several sections;
no missing requirements have been inferred from them. The course recommends
working on `feature/auth-api`, opening a PR against `main` with protection
and verification notes, sharing it with the instructor, and merging only
after approval.
