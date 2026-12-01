# API Documentation — JAN-DRISHTI AI (`/api/v1`)

Interactive OpenAPI/Swagger documentation is served at `/docs` and `/openapi.json` when the backend is running.

All `/api/v1/*` endpoints (except `/api/v1/auth/login`) require:
- `Authorization: Bearer <jwt_token>`
- `X-CSRF-Token: <csrf_token>` on mutating (`POST`, `PATCH`, `PUT`, `DELETE`) browser requests when `jd_csrf` cookie is present.

## Endpoints

| Method | Path | Permission Required | Description |
|---|---|---|---|
| `GET` | `/health` | Public | Health, `demo_mode`, `ai_provider`, and `model_version` status |
| `POST` | `/api/v1/auth/login` | Public (Rate-limited) | Authenticate officer/analyst and issue JWT + CSRF token |
| `GET` | `/api/v1/auth/me` | Authenticated | Current user profile, role, scope, and permission list |
| `GET` | `/api/v1/reference-data` | Authenticated | Departments, MP districts, and grievance categories |
| `GET` | `/api/v1/dashboard/overview` | `dashboard:read` | Executive KPIs (with definitions/formulas), trends, distributions, emerging alerts |
| `GET` | `/api/v1/grievances` | `grievances:read` | Paginated, scoped, PII-redacted grievance explorer with full filters |
| `GET` | `/api/v1/clusters` | `clusters:read` | Spatio-temporal & semantic complaint clusters |
| `GET` | `/api/v1/clusters/{id}` | `clusters:read` | Cluster details with grouping explanation and sample records |
| `GET` | `/api/v1/root-causes` | `root_cause:read` | Explainable root-cause hypotheses with evidence ledger |
| `POST` | `/api/v1/root-causes/{id}/review` | `root_cause:review` | Officer `accept` / `reject` / `amend` decision with audit trail |
| `GET` | `/api/v1/root-causes/{id}/report` | `reports:export` | Downloadable Markdown analytical brief for the hypothesis |
| `GET` | `/api/v1/interventions` | `interventions:read` | Preventive intervention recommendations & assignments |
| `POST` | `/api/v1/interventions` | `interventions:write` | Create preventive intervention linked to a hypothesis |
| `PATCH` | `/api/v1/interventions/{id}` | `interventions:write` | Assign owner, set deadline, update status, log post-repeat count |
| `GET` | `/api/v1/analytics/repeat-complaints` | `analytics:read` | Duplicate vs reopened vs legitimate repeat vs multi-citizen breakdown |
| `GET` | `/api/v1/analytics/geographic-hotspots` | `analytics:read` | District & block aggregated hotspots (illustrative map data) |
| `GET` | `/api/v1/analytics/impact-tracker` | `analytics:read` | Before/after intervention recurrence analysis with baseline caveats |
| `POST` | `/api/v1/data/import` | `data:import` | Secure CSV upload with schema check, PII redaction, near-dup detection |
| `GET` | `/api/v1/data/imports` | `analytics:read` | Import job history and data quality reports |
| `GET` | `/api/v1/models/versions` | `analytics:read` | AI model version registry and evaluation benchmarks |
| `GET` | `/api/v1/audit-logs` | `audit:read` | Immutable audit trail (State Admin & Read-only Auditor only) |
