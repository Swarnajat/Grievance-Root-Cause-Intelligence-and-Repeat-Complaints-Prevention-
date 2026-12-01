# Testing Strategy & Verified Results — JAN-DRISHTI AI

## 1. Test Layers
1. **Backend Unit, Integration, AI, Security & Performance (`pytest`)**
   - `backend/tests/test_auth_rbac.py` — Unauthenticated `401`, invalid credentials `401`, horizontal department/district isolation (`phe.officer`, `sehore.collector`), read-only enforcement (`state.auditor`), and analyst review restriction (`data.analyst`).
   - `backend/tests/test_pii_and_nlp.py` — PII redaction (Aadhaar, mobile phones, emails, English & Hindi names, house addresses), Hindi/Hinglish/English detection, multilingual classification, near-duplicate cosine similarity vs false-positive separation, and explainable root-cause evidence generation.
   - `backend/tests/test_api_integration.py` — Executive KPI definitions/formulas, 420-complaint Sehore PHE showcase cluster, officer `accept`/`amend`/`reject` workflow + audit trail, repeat/geo/impact endpoints, and Markdown report export.
   - `backend/tests/test_security_and_import.py` — CSV schema validation, PII scrubbing during upload, CSV formula-injection neutralisation (`'=`), malicious `.exe` & malformed CSV rejection, SQL-injection payload safety, and CSRF mismatch `403`.
   - `backend/tests/test_performance.py` — Dashboard latency, pagination latency, 100-row bulk CSV import benchmark, and concurrent dashboard requests.
2. **Frontend Component, Validation, Error-State & i18n (`vitest` + React Testing Library)**
   - `frontend/src/test/App.test.tsx` — Permanent `DEMO ENVIRONMENT` banner & non-punitive guardrail rendering, Zod login validation errors, 401 server error alert, English/Hindi switcher, authenticated dashboard & root-cause provenance labels.
3. **End-to-End & WCAG 2.2 AA Accessibility (`playwright` + `axe-core`)**
   - `frontend/e2e/workflow.spec.ts` — Full multi-module officer navigation + `axe-core` WCAG 2.0/2.2 A & AA scan.

## 2. Running Tests

### Backend
```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -v
```
**Observed Result:** `21 passed` in `5.65s`.

### Frontend Unit/Component & Build
```powershell
cd frontend
npm test
npm run build
```
**Observed Result:** `5 passed` (`1 test file`) in `4.89s`; `tsc -b && vite build` exited `0`.

### End-to-End (Playwright)
Start backend (`uvicorn app.main:app --port 8000`) and frontend (`npm run dev`), then run:
```powershell
cd frontend
npx playwright test
```
