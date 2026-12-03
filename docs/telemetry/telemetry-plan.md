# HealthCore Telemetry Plan

## Executive summary

HealthCore has operational blind spots across supply purchasing, consumption, replenishment risk, expiry, authentication, API performance, and user navigation. Telemetry will answer those questions without collecting patient or clinical-record data.

The plan is limited to `Product`, `InboundOrder`, `OutboundOrder`, `clinic`, `department`, staff-operated system actions, and technical events. It will support network operations, compliance review, and later executive reporting.

## Mandatory metrics

All five events below are mandatory from the HealthCore telemetry briefing.

### Mandatory: `inbound_order_created`

- **Fires:** A clinic receives supplies from a vendor.
- **Data components:** `clinic_id`, `country`, `product_id`, `product_category`, `quantity`, `vendor_id`, `order_id`.
- **Touchpoints:** Inbound inventory order completion.
- **Hypothesis -> decision:** We need to know purchasing volume and vendor mix by clinic and country, so we can consolidate purchasing and negotiate better terms.
- **Delivery:** batch, with a 30-second maximum delivery delay.
- **PII:** no; `vendor_id` and operational IDs only.

### Mandatory: `outbound_order_created`

- **Fires:** A department records consumption of a supply.
- **Data components:** `clinic_id`, `country`, `product_id`, `product_category`, `quantity`, `department`, `order_id`.
- **Touchpoints:** Outbound inventory order completion.
- **Hypothesis -> decision:** We need to know supply consumption by clinic and department, so we can adjust replenishment at the clinic level.
- **Delivery:** stream for critical supplies, batch aggregation otherwise; event within 60 seconds.
- **PII:** no; `department` is an operational area, never a patient or diagnosis.

### Mandatory: `stock_threshold_triggered`

- **Fires:** Supply stock at a clinic falls below its configured minimum.
- **Data components:** `clinic_id`, `country`, `product_id`, `product_category`, `quantity`, `threshold`, `department`.
- **Touchpoints:** Outbound order completion or scheduled stock recalculation.
- **Hypothesis -> decision:** We need to know which clinics repeatedly run short of critical supplies, so operations can prioritise restocking and escalate to Clinical Operations.
- **Delivery:** stream; alert consumers must receive it within 60 seconds.
- **PII:** no.

### Mandatory: `direct_stock_edit_rejected`

- **Fires:** A staff user attempts direct stock modification outside an inbound or outbound order and the system rejects it.
- **Data components:** `clinic_id`, `country`, `product_id`, `product_category`, `attempted_quantity`, `reason`, `quantity`.
- **Touchpoints:** Direct-edit validation and permission checks.
- **Hypothesis -> decision:** We need to know where traceability controls are bypassed, so we can reinforce training or permissions at the affected clinic.
- **Delivery:** stream for security and operations follow-up.
- **PII:** no; `userId` is a pseudonymous envelope field, not a property.

### Mandatory: `supply_expiry_flagged`

- **Fires:** A supply batch approaches expiry, within 30 days.
- **Data components:** `clinic_id`, `country`, `product_id`, `product_category`, `quantity`, `expiry_date`, `department`.
- **Touchpoints:** Product expiry data and scheduled expiry evaluation.
- **Hypothesis -> decision:** We need to identify near-expiry stock before waste or compliance risk, so staff can prioritise controlled use or disposal.
- **Delivery:** stream for urgent expiry windows; batch for the daily expiry scan.
- **PII:** no.

## Inventory flow mapping

Authenticated supply operations follow this instrumentation path:

1. `login_failed` or successful session access establishes the operator context.
2. `inbound_order_validation_failed` or `inbound_order_created` records a supplier receipt attempt.
3. `outbound_order_validation_failed` or `outbound_order_created` records clinical consumption.
4. `stock_threshold_triggered` fires after recalculation when minimum stock is crossed.
5. `direct_stock_edit_rejected` fires if traceability controls are bypassed.
6. `supply_expiry_flagged` fires from an expiry scan.
7. `api_latency_recorded` monitors the operations above.

## Broad opportunity catalogue

### Inventory and business

- `inbound_order_validation_failed` - identified opportunity - batch - no PII - detects repeated bad receipt submissions.
- `outbound_order_validation_failed` - identified opportunity - stream - no PII - detects overspend or invalid supply actions immediately.
- `supplier_directory_viewed` - identified opportunity - batch - no PII - measures operational directory usage.
- `order_status_summary_viewed` - identified opportunity - batch - no PII - identifies operational dashboard usage.

### Authentication

- `login_failed` - identified opportunity - stream - no password, email, or token; records `reason` and operator role only.
- `session_expired` - identified opportunity - batch - no PII beyond pseudonymous user/session IDs.

### Performance

- `api_latency_recorded` - identified opportunity - stream for thresholds or batch for percentiles - no request bodies.
- `frontend_web_vital_recorded` - identified opportunity - batch - no route data beyond a page category allowlist.

### Errors

- `frontend_error_caught` - identified opportunity - stream for repeatable errors - no stack text or DOM data in properties.
- `api_request_failed` - identified opportunity - stream for 5xx responses - no request/response bodies or credentials.

### Navigation

- `section_viewed` - identified opportunity - batch - no patient or employee names.
- `search_filter_applied` - identified opportunity - batch - only filter category, not free-text search values.

## Event Envelope

Every event includes:

| Field           | Type                     | Required | Purpose                                                        |
| --------------- | ------------------------ | -------- | -------------------------------------------------------------- |
| `eventId`       | UUID string              | yes      | Idempotency and deduplication                                  |
| `timestamp`     | ISO 8601 string          | yes      | UTC event time                                                 |
| `sessionId`     | opaque UUID string       | yes      | Browser or API session                                         |
| `userId`        | pseudonymous UUID string | yes      | Authenticated operator; hash or random UUID if policy requires |
| `event_type`    | string                   | yes      | Entity-action taxonomy                                         |
| `schemaVersion` | string                   | yes      | Contract version, initially `1.0.0`                            |
| `requestId`     | string                   | yes      | Correlates frontend, API, and logs                             |
| `properties`    | object                   | yes      | Event-specific allowlist only                                  |

No envelope field or property may contain passwords, bearer tokens, patient names, medical record identifiers, diagnoses, free-text clinical notes, or raw employee names.

## Property allowlists and stream/batch rationale

- Inventory events: `clinic_id`, `country`, `product_id`, `product_category`, `quantity`; `department` only for outbound and expiry context.
- Direct stock edits: `attempted_quantity`, `reason`, plus minimum inventory fields.
- Authentication: `reason`, `role`, `auth_method`; never email or password.
- Performance: `route`, `duration_ms`, `status_code`, `metric_name`, `metric_value`; never query-string values or response bodies.
- Errors: `error_code`, `route_category`, `status_code`, `component`; never stack text or raw exceptions.
- Navigation: `section`, `filter_category`; never free-text search values.

## High-frequency strategy

- Frontend navigation and Web Vitals are sampled and batched every 10 seconds or 20 events.
- API latency and 5xx errors are aggregated over a 60-second window before batch publication.
- Stock threshold and expiry events stream immediately because restocking and compliance actions are time-sensitive.
- Login failures and direct stock edit rejections stream immediately to support security follow-up.

## Delivery and storage mapping

- `stream`: use for urgent operational decisions, security follow-up, and threshold escalation.
- `batch`: use for dashboards, navigation analysis, vendor trends, and daily compliance summaries.
- The storage table maps `timestamp`, `event_type`, and fixed `service=backoffice` to columns. `level` is `error` for `api_request_failed` and `frontend_error_caught`, `warn` for event types ending in `_failed` or `_rejected`, and `info` otherwise. `value` uses the first available numeric property in this priority: `metric_value`, `duration_ms`, `quantity`; `message` remains null because the event contract has no reviewed message field.
- Store only events that pass the envelope and per-event property schema. `tags` contains the validated allowlist properties plus the envelope fields `eventId`, `sessionId`, `userId`, `schemaVersion`, and `requestId` for deduplication and correlation. `userId` must remain a pseudonymous UUID and is still treated as sensitive personal data; no patient identifiers or free text are stored. No other envelope fields are duplicated in `tags`.
- Use UTC timestamps and retain only schema-required dimensions needed for the operating questions.
- The API validates each event independently and persists accepted rows with one bulk insert per batch. Stored events are immutable; the API exposes no update or delete operation.

## Risks and exclusions

Discarded or excluded events:

- **Patient-level booking or appointment events:** excluded because the inventory telemetry briefing prohibits PHI and this system is not the patient record system.
- **Email, full name, password, raw token, or session cookie:** excluded to prevent identity and credential leakage.
- **Unbounded frontend route parameters:** excluded because they can carry identifiers or free-text values.
- **Raw API request/response bodies:** excluded due to data volume and PHI/credential risk.
- **Every UI click:** excluded due to low signal and high telemetry volume.
- **High-cardinality vendor free text:** excluded unless mapped to an approved allowlisted identifier.

## Implementation acceptance

- Mandatory event count: 5.
- Additional event count: 12.
- Total event count: 17.
- Categories covered: Inventory/business, authentication, performance, errors, navigation.
- At least five inventory-flow instrumentation points are defined.
- Every event has a hypothesis, decision, property allowlist, PII treatment, and stream/batch rationale.
