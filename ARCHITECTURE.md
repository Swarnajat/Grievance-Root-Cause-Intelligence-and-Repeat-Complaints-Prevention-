# Architecture Overview — JAN-DRISHTI AI

**Product Identity:** JAN-DRISHTI AI (*Madhya Pradesh Grievance Intelligence System* — *"From Grievance Resolution to Grievance Prevention"*)

## 1. System Context & Boundary
JAN-DRISHTI AI is a read/analytics overlay on top of **CM Helpline 181** and line-department grievance exports. It **does not** replace citizen intake or ticket disposal workflows; instead, it converts grievance records into:
1. **Repeat-Complaint & Near-Duplicate Signals** (distinguishing duplicate submissions, reopened tickets, single-citizen repeats, and multi-citizen shared infrastructure failures).
2. **Explainable Root-Cause Hypotheses** (explicitly labelled as AI-generated until verified by an authorised officer).
3. **Preventive Interventions & Before/After Impact Measurement** (with historical baseline comparison and explicit correlation-vs-causation caveats).

## 2. Layered Modular Architecture

```
+-------------------------------------------------------------------+
|                        Frontend (React + TS)                      |
|  Vite + Tailwind + TanStack Query + RHF/Zod + Recharts + Leaflet  |
|  [WCAG 2.2 AA | EN/HI i18n | Permanent DEMO DATA Provenance Bar]  |
+---------------------------------+---------------------------------+
                                  | HTTPS / REST JSON (/api/v1)
                                  v
+-------------------------------------------------------------------+
|                      FastAPI Application Layer                    |
|  Auth/JWT + RBAC + Dept/District Scope + Rate Limit + CSRF Check  |
+----------------+--------------------------------+-----------------+
                 |                                |
                 v                                v
+--------------------------------+  +-------------------------------+
|       Domain & Services        |  |   AI Intelligence Pipeline    |
|  - analytics_service           |  |  - PIIRedactor                |
|  - governance_service          |  |  - MultilingualNLPEngine      |
|  - import_service              |  |    (Hindi/Hinglish/English)   |
|  - seed_service                |  |  - TF-IDF + SVD Embeddings    |
|  - tasks (Celery / fallback)   |  |  - Cosine Similarity &        |
+----------------+---------------+  |    Near-Duplicate Clustering  |
                 |                  |  - Explainable RootCauseEngine|
                 v                  +-------------------------------+
+--------------------------------+
|   Relational Persistence       |
|  SQLAlchemy 2.0 + Alembic      |
|  PostgreSQL + PostGIS (prod)   |
|  SQLite (local demo mode)      |
|  Redis (cache/broker optional) |
+--------------------------------+
```

## 3. Role-Based Access & Data Isolation
- **State Administrator:** Full cross-department and cross-district read/review/intervention/import/audit access.
- **Department Officer:** Scoped server-side to their assigned `department_id` across districts; can verify/reject hypotheses and manage departmental interventions.
- **District Officer:** Scoped server-side to their assigned `district_id` across departments; can review district clusters and track district interventions.
- **Data Analyst:** Read access across analytical modules + CSV import & model evaluation; cannot perform final officer verification of hypotheses.
- **Read-only Auditor:** Read-only access to dashboards, root-cause records, interventions, impact tracker, and full audit logs; all mutating endpoints return `403 Forbidden`.

## 4. AI Service Abstraction & Deterministic Fallback
All embedding, similarity, clustering, and hypothesis logic sits behind typed interfaces in `backend/app/ai/interfaces.py`:
- `TextEmbedder` (`MultilingualTfidfEmbedder` in `deterministic_demo` mode; swappable for sovereign multilingual sentence-transformers in production).
- `ComplaintClusterer` (`AgglomerativeSimilarityClusterer`).
- `HypothesisGenerator` (`ExplainableRootCauseEngine`).
- When Redis/Celery or external AI services are unavailable, the backend seamlessly executes deterministic in-process analytics without crashing or fabricating results.
