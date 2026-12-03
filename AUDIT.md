# Frontend Performance Audit

## Scope

The audit covers the HealthCore public website and backoffice in production mode (`npm run build` followed by `npm run start`). The public website was audited at `/` in desktop and mobile modes. The protected backoffice overview cannot paint without authentication, so usable backoffice evidence was collected at `/login` in desktop and mobile modes.

## Baseline scores

| App        | Page     | Mode    | Performance | Accessibility | Best Practices |         SEO |
| ---------- | -------- | ------- | ----------: | ------------: | -------------: | ----------: |
| Website    | `/`      | desktop |          99 |            96 |             96 |         100 |
| Website    | `/`      | mobile  |          92 |   Not emitted |    Not emitted | Not emitted |
| Backoffice | `/login` | desktop |          99 |            96 |             96 |         100 |
| Backoffice | `/login` | mobile  |          95 |   Not emitted |    Not emitted | Not emitted |

The protected backoffice `/` route returned `NO_FCP` when audited without a local authentication token. The route is intentionally guarded by `AuthGate`, so no score was recorded for that unauthenticated run.

## Core Web Vitals

| App and mode                    |   LCP |   CLS |    TBT |
| ------------------------------- | ----: | ----: | -----: |
| Website desktop before          | 0.7 s | 0.011 |   0 ms |
| Website mobile before           | 2.3 s | 0.002 | 210 ms |
| Backoffice login desktop before | 0.7 s |     0 |   0 ms |
| Backoffice login mobile before  | 2.3 s |     0 |  20 ms |

## Issues and root causes

### 1. Render-blocking external font stylesheet

- Location: `uis/website/app/globals.css` and `uis/backoffice/app/globals.css`
- Symptom: Both frontends issued an external Google Fonts `@import` before local CSS rendering.
- Root cause: Font discovery and download depend on an external CSS request and are not optimized by Next.js.
- Correction: Use `next/font/google` with `display: swap`, preload/self-host generated font assets, and reference the font CSS variables.

### 2. Repeated website section headings

- Location: `uis/website/components/home-page.tsx`
- Symptom: The services and locations sections repeated the same eyebrow/title/intro structure.
- Root cause: Copying the markup across sections makes layout changes and performance-sensitive heading styling harder to keep consistent.
- Refactor: `SectionHeading` centralizes the repeated structure without changing content or routing.

### 3. Repeated backoffice metric cards

- Location: `uis/backoffice/app/page.tsx` and `lib/milestone-two/dashboard-metrics.ts`
- Symptom: Each synthetic dashboard metric repeated the same card markup.
- Root cause: A small mapped data model was coupled directly to repeated JSX and styling.
- Refactor: `DashboardMetric` owns card markup and accepts typed metric data.

## Agent skill status

No external performance agent skill was installed. The corrections were derived from the measured Lighthouse reports and verified Next.js production builds.

## Evidence

- JSON and HTML reports: `audit/before/` and `audit/after/`
- PNG captures: matching `*.png` files in both audit folders
