# Technical Context — HealthCore Digital

## Stack

| Layer    | Technology               | Notes                                           |
| -------- | ------------------------ | ----------------------------------------------- |
| Frontend | Next.js (App Router)     | `/uis/backoffice/`                              |
| Styling  | Tailwind CSS             | `/uis/backoffice/app/globals.css`               |
| Backend  | FastAPI (Python)         | `/services/` — independent service applications |
| Language | TypeScript               | Strict mode (via `tsconfig.json`)               |
| Types    | `packages/shared-types/` | Shared TypeScript interfaces used across apps   |

## Architectural Decisions

1. **Monorepo structure** — Apps live under `/uis` (frontends), services under `/services` (when created), shared code under `/packages/`, and data pipelines under `/pipelines/`.
2. **API boundaries** — Frontend requests are made through the relevant app's API utilities; avoid duplicating request logic across components.
3. **Service boundaries** — FastAPI services remain independently configured and tested under `/services/`.

## Repository Layout

```
ai-engineering-company-project-monorepo/
├── healthcore-BRIEFING.en.md # Canonical company briefing — HealthCore
├── CONTEXT.md               # Milestone 4 context (agent governance, stack, folder map)
├── AGENTS.md                # Agent protocol (this milestone)
├── .agents/
│   ├── rules/               # Scoped agent rules
│   └── skills/              # Reusable agent skills (SKILL.md)
├── memory-bank/             # Persistent project memory
│   ├── projectbrief.md      # Business goals, KPIs, data model
│   ├── techContext.md        # This file
│   └── progress.md          # Living status log
├── uis/                     # Frontend projects
│   ├── website/             # Public corporate website (future)
│   ├── backoffice/          # Internal admin app (future)
├── services/                # Backend APIs and services
│   ├── api/                 # Incident analysis API
│   ├── incident-api/        # Incident API service package
│   └── supplier-directory-api/ # Supplier directory API
├── packages/
│   └── shared-types/        # Shared TypeScript/JSON types
├── pipelines/
│   └── data/                # ETL / data pipeline scripts
├── apps/                    # General applications
├── skills/                  # Course-provided skill stubs
└── index.html               # Static landing page
```

## Technical Constraints

- **Monorepo tooling**: No workspace package manager configured yet (no `pnpm-workspace.yaml` committed). Individual apps have their own `package.json`.
- **Deployment**: Static hosting assumed for frontends. API is external (mock endpoint).
- **Python environment**: `.venv/` exists for data pipeline scripts under `pipelines/`.
- **CI / formatting**: No formatter or linter config yet — agent must not add one without human confirmation.
- **Lockfiles**: `pnpm-lock.yaml` and `node_modules/` are gitignored patterns; do not commit them.

## Folder Conventions

| Path              | Purpose                                                       |
| ----------------- | ------------------------------------------------------------- |
| `/uis/website`    | Public corporate website (home `/`, brand/copy from BRIEFING) |
| `/uis/backoffice` | Internal app with own layout (entry view on `/`)              |
| `/services`       | Independent backend APIs and services                         |
