# JAN-DRISHTI AI — Grievance Root-Cause Intelligence & Repeat-Complaint Prevention Platform

**Subtitle:** Madhya Pradesh Grievance Intelligence System  
**Tagline:** *From Grievance Resolution to Grievance Prevention*

> **DEMONSTRATION DATA NOTICE:** This application runs in demonstration mode with **100% synthetic Madhya Pradesh grievance data** (including a seeded 420-complaint Public Health Engineering scenario across 12 villages in Sehore over 60 days). It is an analytical decision-support overlay over CM Helpline 181—not a replacement for ticket intake, and never presents synthetic figures as official Government of Madhya Pradesh statistics.

## Core Capabilities
1. **Executive Intelligence Dashboard** — 8 KPIs with explicit definitions and formulas, weekly trends, department distribution, district concentration, emerging alerts, and preventive action performance.
2. **Grievance Intelligence Explorer** — Searchable Hindi, Hinglish, and English grievance explorer with automatic PII redaction (`PIIRedactor`), semantic similarity grouping explanations, and complaint lifecycle timeline.
3. **AI Root-Cause Analysis Engine** — Synthesizes candidate root-cause hypotheses with **Supporting**, **Contradictory**, and **Missing Evidence**, confidence interpretations, verification steps, downloadable Markdown reports, and an officer review workflow (`Accept`, `Amend`, `Reject`) recorded in an immutable audit trail.
4. **Repeat Complaint Intelligence** — Distinguishes duplicate submissions, reopened grievances after disposal, legitimate repeats, and multi-citizen reports of the same underlying service-delivery failure.
5. **Geographic Intelligence Dashboard** — Illustrative Madhya Pradesh district/block concentration map (Leaflet) with drill-down panels; individual complainant locations are never exposed.
6. **Preventive Intervention Engine & Impact Tracker** — Assign owners, set deadlines, track completion evidence, and compare before-and-after repeat trends against control baselines with explicit correlation-vs-causation caveats.
7. **Officer Workspace, RBAC & Data Governance** — Role-based access across 5 roles (`state_admin`, `department_officer`, `district_officer`, `data_analyst`, `auditor`), schema-validated CSV ingestion with PII scrubbing, model evaluation registry, and audit timeline.

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLAlchemy + Multilingual NLP)
```powershell
cd backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
OpenAPI docs: `http://127.0.0.1:8000/docs`

### 2. Frontend (React + TypeScript + Vite + Tailwind)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Production Containerised Stack (PostgreSQL + PostGIS + Redis + Celery)
```bash
cp .env.example .env
# Edit SECRET_KEY and POSTGRES_PASSWORD in .env
docker compose up --build
```

## Seeded Demonstration Accounts
Set `DEMO_USER_PASSWORD` in your environment before first boot (default local dev seed passphrase: `JanDrishti#Demo2026`; change immediately in any shared environment):
- `state.admin` — State Administrator (full cross-department & cross-district scope)
- `phe.officer` — Department Officer (scoped strictly to Public Health Engineering)
- `sehore.collector` — District Officer (scoped strictly to Sehore district)
- `data.analyst` — Data Analyst (analytics + CSV import; cannot verify hypotheses)
- `state.auditor` — Read-only Auditor (read-only + full audit log access)

## Documentation Index
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [SECURITY.md](SECURITY.md)
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
- [DATA_DICTIONARY.md](DATA_DICTIONARY.md)
- [TESTING.md](TESTING.md)
