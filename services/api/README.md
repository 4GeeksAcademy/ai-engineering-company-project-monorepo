# HealthCore Incident Analyzer API

The FastAPI incident analysis service accepts CSV uploads and provides an
analysis of validation, category, status, country, and satisfaction metrics.

All `/api/incidents/*` endpoints require a valid ADMIN bearer token issued by
the Supplier Directory API. The service validates tokens with the configured
identity authority on each request and fails closed when that authority or its
service credential is unavailable. Analysis export caches are isolated by
administrator identity.

Configure `HC_INCIDENT_IDENTITY_API_URL` and
`HC_INCIDENT_IDENTITY_SERVICE_TOKEN` in the service environment. The token must
match the Supplier API's `IDENTITY_SERVICE_TOKEN`; see `.env.example`. Do not
commit actual `.env` secrets.

Run locally from this directory with `uvicorn src.app:app --reload --port 8001`.