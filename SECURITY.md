# Security Architecture & Threat Model — JAN-DRISHTI AI

## 1. Security Posture & Design Principles
JAN-DRISHTI AI is an analytical decision-support layer operating over CM Helpline 181 grievance datasets. It is **not** a citizen-facing portal and **never** performs automated adverse or punitive action against citizens or officers.

Core principles:
- **Privacy by Design & Data Minimisation:** Personal names, phone numbers, Aadhaar numbers, email addresses, and street-level house addresses are not required for root-cause analytics and are scrubbed at ingestion via `PIIRedactor`.
- **Fail-Closed Authorisation:** All analytical and governance APIs require authenticated JWT sessions and enforce server-side Role-Based Access Control (RBAC) plus row-level Department/District scoping.
- **No Secret Leakage:** Signing keys and database credentials are read exclusively from environment variables (`app/core/config.py`). No credentials or secrets exist in frontend bundles.
- **Honest Provenance:** Outputs distinguish `DEMO DATA`, `AI-generated hypothesis`, `Pending departmental verification`, `Verified by authorised officer`, and `Rejected after review`.

## 2. Threat Model & Mitigated Controls

| Threat | Vector | Implemented Control |
|---|---|---|
| **T1: Unauthorised Access / Privilege Escalation** | Forged JWT, role tampering, horizontal scope bypass (Department A reading Department B) | Signed HS256 JWT (`PyJWT`), bcrypt password hashing (`bcrypt`), server-side `require_permission(...)` dependencies, automatic `department_id` / `district_id` query filtering for Department & District Officers. |
| **T2: Citizen PII Exposure** | Citizen phone/Aadhaar/names inside free-text descriptions or resolution remarks; leaking in API responses or logs | Mandatory `PIIRedactor.redact()` at CSV import and seed ingestion; structured log filter stripping sensitive text fields; Explorer UI displays only `redacted_description` and `redacted_remarks`. |
| **T3: SQL Injection & XSS** | Malicious filter query strings or grievance text payloads (`<script>`) | Parameterised SQLAlchemy ORM queries; Pydantic v2 strict input validation; React automatic JSX escaping; CSP-friendly rendering without `dangerouslySetInnerHTML`. |
| **T4: Malicious File Upload** | Oversized CSV, binary disguised as `.csv`, CSV formula injection (`=CMD|...`), malformed encodings | Strict `.csv` extension + MIME/UTF-8 text validation; `MAX_UPLOAD_BYTES` (5 MB) limit; formula-prefix neutralisation (`'=` / `'+` / `'-` / `'@`) on export and ingestion; schema column allowlist. |
| **T5: CSRF & Cross-Origin Abuse** | State-changing POST/PATCH from untrusted origin | Explicit CORS origin allowlist (`ALLOWED_ORIGINS`); double-submit/custom `X-CSRF-Token` validation on mutating requests when enabled. |
| **T6: Brute-Force / DoS** | High-rate login attempts or repeated heavy analytics calls | Sliding-window rate limiter middleware (`RATE_LIMIT_PER_MINUTE`) + stricter login limiter; server-side pagination (`limit <= 100`); cached/precomputed analytics. |
| **T7: Unaudited Governance Decisions** | Silent acceptance/rejection of AI hypotheses or interventions | Immutable `audit_logs` table recording actor, role, entity, action, before/after state, justification, and UTC timestamp. |

## 3. Remaining Risks & Production Hardening Checklist
1. **TLS Termination:** In deployment, place FastAPI behind a reverse proxy (Nginx/ALB) enforcing TLS 1.3 and HSTS.
2. **Database Encryption at Rest:** Enable PostgreSQL TDE / encrypted cloud block storage and encrypted backups.
3. **Key Management:** Inject `SECRET_KEY` via HashiCorp Vault / cloud KMS rather than `.env` files, and rotate keys on schedule.
4. **External Identity Integration:** Replace local demo auth store with Madhya Pradesh SSO / Parichay OIDC/SAML2 before state-wide rollout.
5. **Model Governance:** Before switching `AI_PROVIDER` from `deterministic_demo` to a sovereign LLM/embedding host, run bias and false-positive audits per department and language (`Hindi`, `Hinglish`, `English`).
