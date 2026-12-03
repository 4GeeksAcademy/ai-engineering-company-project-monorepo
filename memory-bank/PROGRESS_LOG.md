# HealthCore Progress Log

Purpose: maintain an append-only timeline of milestone and implementation progress.

## Log Entries

Use this format for each entry:

- Date: YYYY-MM-DD
- Milestone: name or number
- Area: folder or feature
- Change: what was completed
- Next: immediate follow-up

## Entries

- 2026-08-29 | Repo governance | memory-bank | Added mandatory operating rule to use memory-bank for context, technology tracking, and progress updates. | Start logging milestone-specific development updates.
- 2026-08-29 | Repo governance | .agents/rules | Added active rule file to enforce when and how memory-bank must be referenced during implementation tasks. | Use this rule as the default workflow guardrail for future tasks.
- 2026-08-29 | Repo governance | .agents/rules | Added companion rule defining strict one-line templates and validation checks for TECH_STACK and PROGRESS_LOG entries. | Apply template rule to all future memory-bank updates.
- 2026-08-29 | Repo governance | .agents/rules | Added branch origin rule requiring feature branches to use feature/project-name and to be created from the most up-to-date relevant base branch instead of defaulting to main. | Apply this branch workflow for all new projects and features.
- 2026-08-29 | Repo governance | .agents/rules | Updated branch origin rule to use main when main is confirmed up to date with origin/main and no other target branch is specified. | Apply this main-first condition during branch creation.
- 2026-09-11 | Milestone 1 | uis/website | Implemented bilingual semantic landing page with hero, services, why-HealthCore, locations table, footer contact block, and Schema.org MedicalOrganization and MedicalClinic markup. | Review responsive layout on real devices before milestone submission.
- 2026-09-11 | Milestone 1 | uis/website | Implemented patient application form with fieldset grouping, labelled inputs, and required-field markup for all specified field names. | Confirm field names against the milestone specification during review.
- 2026-09-11 | Milestone 1 | uis/website/js | Implemented real-time bilingual validation blocking submission on any error and showing the localized success message on valid submit. | Add automated tests for cross-field validation rules.
- 2026-09-11 | Milestone 1 | uis/website | Removed the insurance section, added French, Arabic, Japanese, and Chinese preferred-language options, and split phone entry into a country-code select plus digits-only number input. | Confirm the reduced field set with the stakeholder.
- 2026-09-11 | Milestone 1 | infra | Exposed the static site on the public Codespaces URL for port 8080 to allow external auditing. | Revoke public port visibility once the external audit is complete.
- 2026-09-16 | Milestone 2 | packages/shared/types and packages/shared/src/utils | Added exact Claim, Appointment, Clinician, and Location models; collection/search helpers; denial, no-show, and CME reports; and claim/clinician business validation. | Add the shared utilities to the next operational dashboard surface.
- 2026-12-02 | Containerization Phase 1 | docs/CONTAINERIZATION_PLAN.md | Recorded syllabus-backed phase gates for UI image, API image, local Compose, and authorized VPS deployment; began UI-only phase on feature/monorepo-containerization. | Implement and verify only the UI image; stop for user review before Phase 2.
- 2026-12-02 | Containerization Phase 1 | uis/Dockerfile and uis/start.sh | Built and ran the UI container with host bind mounts; website and backoffice returned HTTP 200 on ports 3000 and 3001, source touches triggered Next.js recompilation, and Docker stop exited cleanly. | Human review of Phase 1 verification; begin API container only after explicit approval.
- 2026-12-02 | Containerization Phases 2-3 | services/Dockerfile, docker-compose.yml, root .env.example and .gitignore | Built and ran FastAPI through uv with Uvicorn reload; added named network and host ports; verified API docs 200, both Next.js routes 200, source reload, and backoffice-to-api service-name routing. | Prepare VPS deployment only after explicit target and SSH authorization; no production credentials were added.
- 2026-12-02 | Containerization review fixes | docker-compose.yml, root .dockerignore, services/api/auth/recovery.py | Added named TinyDB persistence and recreated the API while verifying supplier, user, profile, and password-reset records survived; corrected environment-driven backoffice recovery URLs; removed the Compose JWT fallback by requiring SECRET_KEY; expanded Docker ignore coverage. Verified website 200, backoffice 200, API docs 200, supplier proxy 401, and git diff check. | VPS deployment remains blocked on explicit target and authorization.
- 2026-12-02 | Frontend performance audit | uis/website, uis/backoffice, AUDIT.md, REPORT.md, audit/ | Added Next.js-managed fonts, extracted SectionHeading and DashboardMetric, and ran Lighthouse against production builds. Website mobile improved 92 to 97 and desktop LCP improved 0.7 s to 0.3 s; backoffice login desktop improved 99 to 100. Protected overview access was documented as unavailable without authentication. | Final lint, test, build, and diff review.
- 2026-12-03 | Backend serialization audit | services/api, docs/serialization-audit.md | Added named incident-analysis response models, separate public/list user projections, explicit 204/CSV response contracts, and OpenAPI regression coverage. Complete API suite passed with 61 tests and 1 opt-in test skipped. | Keep the audit inventory and contracts synchronized as routes change.
- 2026-12-03 | Application caching | services/api/cache.py, CACHING_REPORT.md, two Next.js routes | Added in-process TTL caching for supplier lists, inventory products, and incident summaries with write invalidation; added API timing middleware and frontend lazy loading/memoization. Complete API suite passed with 64 tests and 1 opt-in test skipped; both frontend builds and 24 backoffice tests passed. | Re-measure cached endpoints under realistic production row counts and traffic.
- 2026-12-03 | Telemetry plan | docs/telemetry/telemetry-plan.md, docs/telemetry/event-schemas.json | Designed 17 named events: 5 mandatory HealthCore inventory events and 12 additional events across inventory, authentication, performance, errors, navigation, and operations. Added envelope, allowlists, PII rules, stream/batch rationale, flow mapping, and exclusions. | Instrument the approved plan in capture/storage milestones.
- 2026-12-03 | PostgreSQL caching validation | services/api/tests/test_inventory_postgres.py | Provisioned a disposable loopback PostgreSQL 16 test_inventory database and ran the opt-in concurrency test successfully: one of two simultaneous 7-unit consumptions against 10 units was created and one was rejected. Temporary schema and container were removed. | Retain a real production database migration/deployment gate; no production database was changed.
- 2026-12-03 | Telemetry storage | services/api, docs/telemetry/telemetry-plan.md | Replaced the telemetry stub with individual event validation, partial acceptance, a single PostgreSQL bulk insert, the append-only JSONB table migration, and persisted tag mapping. All 73 API tests passed with no skips; the frontend was unchanged. | Apply the migration only to an explicitly approved database after schema reconciliation.
