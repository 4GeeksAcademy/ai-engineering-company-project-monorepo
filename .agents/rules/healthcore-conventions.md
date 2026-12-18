# Rule: HealthCore Conventions

**Scope**: `always-on` — applies to every session and every file modification.

---

## 1. Import Paths

- All API calls must go through `uis/<app-name>/lib/api.ts` — components must not call `fetch` directly.
- Shared types are imported from `@shared-types` (configured via `tsconfig.json` paths) or via relative paths to `packages/shared-types/index.ts`.
- Hooks go in `uis/<app-name>/hooks/`, components in `uis/<app-name>/components/`.

## 2. New Code Placement

| Type                       | Location                         |
| -------------------------- | -------------------------------- |
| New frontend app           | `uis/<app-name>/`                |
| New backend service        | `services/<service-name>/`       |
| Shared TypeScript type     | `packages/shared-types/index.ts` |
| Data pipeline / ETL script | `pipelines/data/`                |

## 3. Validation

Before opening a PR, run:

- `tsc --noEmit` in the app directory to verify types.
- `npm run lint` or `next lint` if a linter config exists in the app.
