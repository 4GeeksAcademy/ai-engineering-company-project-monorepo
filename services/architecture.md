# HealthCore Digital — Backend Architecture

> **Status:** ✅ Implemented — Milestone 5 — Backend
> **Last updated:** 2026-11-30
> **Implementation:** [`services/talent-pipeline-api/`](./talent-pipeline-api/)
> **Authors:** Engineering Team
> **Context:** This document translates HealthCore's business requirements into concrete architectural decisions for the Talent Pipeline Tracker backend API. The implementation in `services/talent-pipeline-api/` follows this architecture exactly (Layered FastAPI with domain-based modules).

---

## Table of Contents

1. [HealthCore-Specific Assumptions](#healthcore-specific-assumptions)
2. [Architecture Pattern Justification](#architecture-pattern-justification)
3. [Proposed Business Domains](#proposed-business-domains)
4. [API Endpoint Assumptions](#api-endpoint-assumptions)
5. [Status and Stage Assumptions](#status-and-stage-assumptions)
6. [Error Handling Assumptions](#error-handling-assumptions)
7. [Auditability Assumptions](#auditability-assumptions)
8. [Future API Growth Assumptions](#future-api-growth-assumptions)
9. [HealthCore-Specific Risks](#healthcore-specific-risks)
10. [Conclusion](#conclusion)

---

## HealthCore-Specific Assumptions

### Business Context

HealthCore Digital supports an outpatient healthcare organization operating **12 clinics across the United States and the United Kingdom**.

Although the Talent Pipeline Tracker is an internal recruiting application, reliable operation is critical because:

- Hiring delays affect clinic staffing.
- Incorrect candidate data can impact recruiting decisions.
- Internal teams must trust company-built software.
- The organization explicitly states that **systems that fail silently are not acceptable**.

Therefore, **reliability, auditability, and maintainability** are higher priorities than rapid feature delivery alone.

### Assumptions

#### Assumption 1: Multiple HR Staff Will Use The System Simultaneously

The original spreadsheet process resulted in candidate information being overwritten accidentally.

This suggests:

- Concurrent access is expected.
- Candidate updates must be persisted immediately.
- Changes should have clear validation rules.
- Data integrity is important.

**Architecture implication:** The backend should centralize business rules and validation within service layers rather than relying on frontend validation alone.

#### Assumption 2: Candidate Information Is Sensitive

The Executive Assistant role requires discretion with sensitive information.

Candidate records may contain:

- Personal names
- Email addresses
- Notes from interviews
- Internal hiring evaluations

**Architecture implication:** The system should be designed with security in mind from the start, including authentication, authorization, and restricted access to candidate notes.

#### Assumption 3: Recruiting Workflows Will Expand

Today, the application supports a single hiring process.

Future hiring efforts may include:

- Nurses
- Clinical administrators
- Managers
- Corporate positions

**Architecture implication:** The system should be organized by **domain** rather than by individual position type to support future growth.

#### Assumption 4: The Frontend And Backend Are Separate Systems

The project requirements indicate a dedicated frontend consuming backend APIs.

**Architecture implication:** The backend should function as an independent service exposing a well-structured REST API.

This requires:

- API versioning
- CORS configuration
- Schema validation
- Consistent response structures

---

## Architecture Pattern Justification For HealthCore

### Selected Pattern: Layered Architecture

The proposed **layered architecture** aligns with HealthCore's need for reliability and maintainability.

```
┌──────────────────────────────────────────┐
│            API Layer                      │
│  Receives requests / Returns responses   │
│  POST /candidates                        │
│  PUT /candidates/{id}                    │
│  GET /candidates                         │
└────────────┬─────────────────────────────┘
             │
┌────────────▼─────────────────────────────┐
│         Service Layer                     │
│  Status transition validation            │
│  Candidate lifecycle rules               │
│  Business workflows                      │
│  e.g. Prevent invalid stage/status moves │
└────────────┬─────────────────────────────┘
             │
┌────────────▼─────────────────────────────┐
│        Repository Layer                   │
│  Database access                         │
│  Query management                        │
└──────────────────────────────────────────┘
```

| Layer                | Responsibility                                                                                                                     |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| **API Layer**        | Receiving requests, returning responses, request validation.                                                                       |
| **Service Layer**    | Status transition validation, candidate lifecycle rules, business workflows. _e.g., prevent invalid candidate stages or statuses._ |
| **Repository Layer** | Database access, query management. Keeps business logic independent from data storage.                                             |

This separation keeps business logic independent from data storage.

---

## Proposed Business Domains

Rather than organizing around technical features alone, domains should reflect HealthCore's recruiting process.

```
src/
├── candidates/
├── notes/
├── recruitment/
├── users/
└── common/
```

### Candidates Domain

Manages:

- Applicant records
- Contact information
- Referral information

### Notes Domain

Maintains:

- Interview notes
- Internal comments
- Historical observations

This aligns with the requirement that notes be visible only within candidate detail views.

### Recruitment Domain

Handles:

- Candidate stages
- Candidate statuses
- Workflow transitions

Examples of statuses:

- `received`
- `in_progress`
- `selected`
- `discarded`

Examples of stages:

- `pending`
- `review`
- `personal_interview`
- `technical_interview`
- `offer_presented`

Business logic for moving candidates through the pipeline belongs here.

### Users Domain

Future location for:

- Recruiters
- HR personnel
- Access control

Even if authentication is minimal now, planning for this domain prevents future restructuring.

---

## API Endpoint Assumptions

The backend has already been developed and deployed. Based on the project requirements and the provided API specification, the frontend application will consume REST endpoints exposed by the Talent Pipeline Tracker backend.

The exact implementation details may vary, but the frontend architecture assumes a resource-oriented API structure similar to the following.

### Candidate Endpoints

#### List Candidates

```
GET /candidates
```

**Purpose:**

- Retrieve all candidates
- Populate the main candidate table

**Expected fields:**

```json
{
  "id": 1,
  "name": "Sarah Johnson",
  "email": "sarah@example.com",
  "position": "Executive Assistant",
  "status": "in_progress",
  "stage": "review"
}
```

#### Candidate Detail

```
GET /candidates/{id}
```

**Purpose:**

- Load a candidate profile
- Display detailed information
- Display associated notes

#### Create Candidate

```
POST /candidates
```

**Purpose:**

- Register a new candidate
- Support referral submissions
- Support manual entry by recruiters

The frontend assumes all required API fields are available in the registration form.

#### Update Candidate

```
PUT /candidates/{id}
```

**Purpose:**

- Correct candidate information
- Update status
- Update stage

This directly supports Diane Foster's requirement to modify candidate information when it arrives incorrectly.

### Notes Endpoints

#### Retrieve Notes

```
GET /candidates/{id}/notes
```

**Purpose:**

- Load notes only when viewing candidate details

This aligns with the requirement that notes should not appear in list views.

#### Add Note

```
POST /candidates/{id}/notes
```

**Purpose:**

- Record interview observations
- Record phone call summaries
- Document recruiter comments

#### Delete Note

```
DELETE /notes/{noteId}
```

**Purpose:**

- Remove notes that are no longer relevant

This is explicitly required in the business request.

---

## Status And Stage Assumptions

The backend exposes **machine-readable values** while the frontend displays **business-friendly labels**.

### Status Mapping

| API Value     | UI Label    |
| ------------- | ----------- |
| `received`    | Received    |
| `in_progress` | In progress |
| `selected`    | Selected    |
| `discarded`   | Discarded   |

### Stage Mapping

| API Value             | UI Label            |
| --------------------- | ------------------- |
| `pending`             | Pending review      |
| `review`              | Under review        |
| `personal_interview`  | Personal interview  |
| `technical_interview` | Technical interview |
| `offer_presented`     | Offer presented     |

The frontend should centralize these mappings in a single location to ensure consistency throughout the application.

**Raw API values must never be displayed to end users.**

---

## Error Handling Assumptions

HealthCore has stated that **operational tools must not fail silently**.

Therefore the frontend should assume API failures may occur and must provide clear feedback.

| Scenario                     | User-facing message                                                 |
| ---------------------------- | ------------------------------------------------------------------- |
| **Network Failure**          | _"Unable to connect to the server. Please try again later."_        |
| **Candidate Update Failure** | _"The candidate could not be updated. Please retry the operation."_ |
| **Validation Failure**       | _"Please complete all required fields."_                            |

**No action should fail without visible user feedback.**

---

## Auditability Assumptions

Because HealthCore previously experienced accidental candidate data overwrites in spreadsheets, the system should be designed with **future auditability** in mind.

Future backend enhancements may include:

- Created date tracking
- Updated date tracking
- User attribution
- Change history
- Activity logs

While not currently required, the proposed architecture should make these additions possible without major restructuring.

---

## Future API Growth Assumptions

The current use case targets a single Executive Assistant search for the Austin headquarters.

Future hiring pipelines may include:

- Nurses
- Clinic Managers
- Medical Assistants
- Administrative Staff
- Corporate Roles

The frontend and backend architecture should therefore assume future support for:

```
GET /positions
GET /requisitions
GET /users
GET /activity
```

This assumption reinforces the decision to organize the backend around **recruiting domains** rather than around a single job opening.

---

## HealthCore-Specific Risks

### Risk 1: Silent Data Loss

The original spreadsheet system already caused accidental overwrites.

- **Impact:** Incorrect candidate decisions, loss of recruiter confidence.
- **Mitigation:** Centralized updates, validation, error logging, clear API responses.

### Risk 2: Candidate Status Inconsistencies

The UI requires human-readable labels but the API stores machine-readable values.

Example:

- **API:** `in_progress`
- **UI:** `In progress`

If mapping is handled inconsistently across the application, users may see incorrect labels.

- **Mitigation:** Centralize status mappings. Maintain one source of truth.

### Risk 3: Unauthorized Access To Notes

Interview notes may contain sensitive hiring observations.

- **Impact:** Privacy concerns, internal policy violations.
- **Mitigation:** Restrict note visibility. Implement authentication and role-based permissions in future iterations.

### Risk 4: Growth Beyond One Vacancy

Today's requirement focuses on an Executive Assistant position in Austin. Future recruiting efforts will likely involve multiple open positions across HealthCore clinics in the US and UK.

- **Mitigation:** The architecture should support multiple positions, multiple hiring pipelines, and additional recruiting workflows without restructuring the core backend.

---

## Initial Technical Decisions and Next Steps

### Technology Choices

| Decision                                              | Rationale                                                                                                                                                                                                      |
| ----------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **FastAPI + Pydantic v2**                             | Native async support, automatic OpenAPI docs (`/docs`, `/redoc`), and robust request/response validation through Pydantic schemas.                                                                             |
| **Layered architecture (API → Service → Repository)** | Keeps business logic independent from HTTP and persistence concerns — the service layer enforces status/stage transitions regardless of the transport or database.                                             |
| **In-memory store with `threading.Lock`**             | Prevents the concurrent-write corruption that Diane Foster's team experienced with shared spreadsheets. The repository abstraction makes swapping to PostgreSQL a localised change.                            |
| **Domain-based module organisation**                  | `candidates/`, `notes/`, `recruitment/`, `users/` map to HealthCore's recruiting process, not to technical layers. New hiring pipelines (nurses, managers, corporate roles) add domains without restructuring. |
| **Environment-based configuration**                   | A `Settings` dataclass reads from environment variables (and `.env` via `python-dotenv`) so the same codebase runs in development, staging, and production without modification.                               |

### Next Steps

1. **PostgreSQL persistence** — Replace `InMemoryDB` with an async SQLAlchemy + PostgreSQL backing store. The repository layer is designed to make this a drop-in change.
2. **Authentication & authorisation** — Add JWT-based auth for recruiters and HR staff. Protect candidate notes with role-based access (the "Unauthorised Access To Notes" risk).
3. **Users and positions domains** — Implement the `users/` and `positions/` domains to support multi-vacancy pipelines and user attribution for auditability.
4. **API versioning prefix** — Introduce `/api/v1` path prefix once the API has external consumers or a second version is needed.

---

## Conclusion

For HealthCore Digital, the recommended approach is a **Layered FastAPI Architecture with domain-based organization**. This design directly addresses the problems described by Diane Foster:

1. **Prevents spreadsheet-style data issues** — Centralized validation and service-layer business rules ensure data integrity even with concurrent access.
2. **Supports multiple HR users** — The backend handles concurrent updates safely.
3. **Provides clear separation of responsibilities** — API, Service, and Repository layers each have distinct, testable concerns.
4. **Protects sensitive candidate information** — Security is considered from the start, with domain boundaries that naturally scope access.
5. **Enables future recruiting growth** across all HealthCore locations — Domain organization (candidates, notes, recruitment, users) accommodates multiple positions, pipelines, and workflows without restructuring.
6. **Creates a reliable system** aligned with the company's expectation that operational tools must not fail silently.
