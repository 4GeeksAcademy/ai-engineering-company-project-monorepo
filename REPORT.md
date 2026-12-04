# Frontend Performance Report

## Changes applied

1. Removed external Google Fonts `@import` from both frontends.
2. Added Next.js `Manrope` and `DM Serif Display` font loading with `display: swap`.
3. Added `SectionHeading` and integrated it into website services and locations sections.
4. Added `DashboardMetric` and integrated it into the backoffice overview metric grid.

## Production score comparison

| App        | Page     | Mode    | Before | After | Delta |
| ---------- | -------- | ------- | -----: | ----: | ----: |
| Website    | `/`      | desktop |     99 |   100 |    +1 |
| Website    | `/`      | mobile  |     92 |    97 |    +5 |
| Backoffice | `/login` | desktop |     99 |   100 |    +1 |
| Backoffice | `/login` | mobile  |     95 |    87 |    -8 |

## Core Web Vitals comparison

| App and mode             | Before LCP | After LCP | Before CLS | After CLS |
| ------------------------ | ---------: | --------: | ---------: | --------: |
| Website desktop          |      0.7 s |     0.3 s |      0.011 |         0 |
| Website mobile           |      2.3 s |     1.8 s |      0.002 |     0.003 |
| Backoffice login desktop |      0.7 s |     0.6 s |          0 |         0 |
| Backoffice login mobile  |      2.3 s |     3.8 s |          0 |         0 |

The backoffice mobile regression is recorded rather than hidden; it may reflect Lighthouse process variability or route/startup conditions and should be investigated before a production sign-off.

## Biggest impact

Next.js-managed font loading and removal of the external CSS import produced the clearest website improvement: mobile Performance rose from `92` to `97`, and desktop LCP fell from `0.7 s` to `0.3 s`. The shared components improve maintainability but are not claimed as the primary metric-driver.

## Validation

- Website lint: passed with two existing unused-variable warnings in `uis/website/js/i18n.js`.
- Website production build: passed.
- Backoffice lint: passed.
- Backoffice tests: 24 passed.
- Backoffice production build: passed.
- Lighthouse reports: production `build` and `start` servers, before and after JSON/HTML reports and PNG captures committed under `audit/`.

## Protected-route limitation

The backoffice `/` route has an authentication gate. Lighthouse auditing it without a token returned `NO_FCP`; therefore, usable backoffice evidence is recorded at `/login`. The same route and modes were used for before and after comparisons.
