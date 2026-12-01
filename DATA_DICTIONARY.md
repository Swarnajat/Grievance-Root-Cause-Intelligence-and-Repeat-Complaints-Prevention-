# Data Dictionary — JAN-DRISHTI AI

All primary keys are **UUIDs** (stored as native UUID / 36-char UUID strings for cross-dialect SQLite & PostgreSQL compatibility). All timestamps are **UTC**.

## Core Entities

### 1. `roles` & `permissions`
- `roles`: `id` (UUID), `name` (`state_admin`, `department_officer`, `district_officer`, `data_analyst`, `auditor`), `display_name`, `description`.
- `permissions`: `id` (UUID), `code` (e.g. `dashboard:read`, `root_cause:review`, `intervention:write`, `data:import`, `audit:read`), `description`.
- `role_permissions`: many-to-many join table.

### 2. `users`
- `id` (UUID), `username` (unique), `full_name`, `email` (unique), `password_hash` (bcrypt), `role_id` (FK -> `roles.id`), `department_id` (nullable FK -> `departments.id`), `district_id` (nullable FK -> `districts.id`), `is_active`, `created_at`.

### 3. `departments` & `districts`
- `departments`: `id`, `code` (`PHE`, `ENERGY`, `FOOD`, `REVENUE`, `PWD`, `URBAN`, `SOCIAL`, `PANCHAYAT`), `name_en`, `name_hi`.
- `districts`: `id`, `code`, `name_en`, `name_hi`, `division`, `centroid_lat`, `centroid_lng`, `geojson_boundary` (illustrative polygon JSON / PostGIS geometry in prod).

### 4. `grievance_categories`
- `id`, `department_id` (FK), `category_name`, `subcategory_name`, `service_standard_days` (SLA days), `keywords_en`, `keywords_hi`.

### 5. `grievances`
- `id` (UUID), `complaint_code` (unique e.g. `MP181-2026-000142`), `department_id` (FK), `district_id` (FK), `category_id` (FK), `block_name` (aggregated block/tehsil — never house address), `village_or_ward` (cluster-level locality), `scheme_code` (optional service scheme ID e.g. `NAL-JAL-SEHORE-04`), `service_type`, `language` (`hi`, `en`, `hinglish`), `redacted_description` (PII-scrubbed text), `redacted_remarks` (PII-scrubbed disposal remarks), `pii_redacted_count`, `status` (`open`, `in_progress`, `resolved`, `reopened`, `closed`), `is_repeat`, `is_reopened`, `repeat_type` (`first_time`, `duplicate_submission`, `legitimate_repeat`, `reopened_grievance`, `multi_citizen_cluster`), `citizen_hash` (salted non-reversible hash for repeat linkage without identity exposure), `near_duplicate_of_id` (nullable FK), `similarity_score`, `cluster_id` (nullable FK -> `grievance_clusters.id`), `registered_at`, `resolved_at`, `is_demo_data`.

### 6. `grievance_clusters`
- `id`, `cluster_code`, `title_en`, `title_hi`, `department_id`, `district_id`, `category_id`, `block_summary`, `scheme_code`, `grievance_count`, `repeat_count`, `unique_locality_count`, `time_window_days`, `first_seen_at`, `last_seen_at`, `cohesion_score`, `grouping_explanation`, `is_emerging_alert`, `model_version_id`.

### 7. `root_cause_hypotheses` & `cluster_evidence`
- `root_cause_hypotheses`: `id`, `cluster_id` (FK), `hypothesis_title`, `hypothesis_description`, `root_cause_category`, `related_complaint_count`, `geographic_concentration`, `time_period_label`, `confidence_score` (0.0–1.0), `confidence_label` (`Low`, `Moderate`, `High`), `confidence_interpretation`, `verification_status` (`ai_generated`, `pending_verification`, `verified_by_officer`, `rejected_after_review`, `amended_by_officer`), `suggested_verification_steps` (JSON list), `provenance_label` (`AI-generated hypothesis` / officer state), `is_demo_data`, `created_at`, `updated_at`.
- `cluster_evidence`: `id`, `hypothesis_id` (FK), `evidence_type` (`supporting`, `contradictory`, `missing`), `summary`, `metric_value`, `source_reference`.

### 8. `officer_reviews`
- `id`, `hypothesis_id` (FK), `reviewer_id` (FK -> `users.id`), `decision` (`accept`, `reject`, `amend`), `amended_description`, `justification`, `reviewed_at`.

### 9. `interventions`, `intervention_assignments`, `intervention_updates`
- `interventions`: `id`, `hypothesis_id` (FK), `department_id` (FK), `district_id` (FK), `title`, `problem_summary`, `recommended_action`, `priority` (`critical`, `high`, `medium`, `low`), `verification_process`, `expected_outcome`, `monitoring_period_days`, `status` (`recommended`, `accepted`, `in_progress`, `completed`, `rejected`), `baseline_repeat_count`, `post_repeat_count`, `control_baseline_change_pct`, `created_at`, `started_at`, `completed_at`.
- `intervention_assignments`: `id`, `intervention_id` (FK), `assigned_to_name`, `assigned_to_role`, `assigned_by_id` (FK), `due_date`, `assigned_at`.
- `intervention_updates`: `id`, `intervention_id` (FK), `updated_by_id` (FK), `status`, `notes`, `evidence_reference`, `created_at`.

### 10. `audit_logs`, `model_versions`, `data_import_jobs`
- `audit_logs`: `id`, `actor_id`, `actor_username`, `actor_role`, `action`, `entity_type`, `entity_id`, `details_json`, `created_at`.
- `model_versions`: `id`, `version_tag`, `provider_name`, `embedding_method`, `clustering_method`, `classification_f1`, `duplicate_precision`, `cluster_silhouette`, `root_cause_acceptance_rate`, `is_active`, `evaluated_at`.
- `data_import_jobs`: `id`, `uploaded_by_id`, `filename`, `file_size_bytes`, `total_rows`, `valid_rows`, `rejected_rows`, `duplicate_rows`, `pii_fields_redacted`, `status`, `quality_report_json`, `created_at`.
