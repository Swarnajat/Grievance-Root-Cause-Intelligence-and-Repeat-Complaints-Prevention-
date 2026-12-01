export type RoleName =
  | 'state_admin'
  | 'department_officer'
  | 'district_officer'
  | 'data_analyst'
  | 'auditor';

export type GrievanceStatus = 'open' | 'in_progress' | 'resolved' | 'reopened' | 'closed';

export type RepeatType =
  | 'first_time'
  | 'duplicate_submission'
  | 'legitimate_repeat'
  | 'reopened_grievance'
  | 'multi_citizen_cluster';

export type VerificationStatus =
  | 'ai_generated'
  | 'pending_verification'
  | 'verified_by_officer'
  | 'rejected_after_review'
  | 'amended_by_officer';

export type EvidenceType = 'supporting' | 'contradictory' | 'missing';
export type ReviewDecision = 'accept' | 'reject' | 'amend';
export type InterventionPriority = 'critical' | 'high' | 'medium' | 'low';
export type InterventionStatus =
  | 'recommended'
  | 'accepted'
  | 'in_progress'
  | 'completed'
  | 'rejected';

export interface UserProfile {
  id: string;
  username: string;
  full_name: string;
  email: string;
  role: RoleName;
  role_display_name: string;
  department_id: string | null;
  department_name: string | null;
  district_id: string | null;
  district_name: string | null;
  permissions: string[];
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  csrf_token: string;
  user: UserProfile;
  demo_mode: boolean;
}

export interface ReferenceDepartment {
  id: string;
  code: string;
  name_en: string;
  name_hi: string;
}

export interface ReferenceDistrict {
  id: string;
  code: string;
  name_en: string;
  name_hi: string;
  division: string;
  centroid_lat: number;
  centroid_lng: number;
}

export interface ReferenceCategory {
  id: string;
  department_id: string;
  category_name: string;
  subcategory_name: string;
  service_standard_days: number;
}

export interface ReferenceDataResponse {
  departments: ReferenceDepartment[];
  districts: ReferenceDistrict[];
  categories: ReferenceCategory[];
  demo_mode: boolean;
}

export interface KpiMetric {
  key: string;
  label: string;
  value: number;
  unit: string;
  delta_label: string | null;
  definition: string;
  calculation_method: string;
  provenance: string;
}

export interface TrendPoint {
  period: string;
  total_grievances: number;
  repeat_grievances: number;
  duplicate_grievances: number;
  repeat_rate_pct: number;
}

export interface DepartmentDistributionItem {
  department_id: string;
  department_code: string;
  department_name: string;
  total_count: number;
  repeat_count: number;
  repeat_rate_pct: number;
}

export interface DistrictConcentrationItem {
  district_id: string;
  district_name: string;
  division: string;
  total_count: number;
  repeat_count: number;
  repeat_rate_pct: number;
  open_clusters: number;
}

export interface RecurringProblemItem {
  cluster_id: string;
  cluster_code: string;
  title_en: string;
  title_hi: string;
  department_name: string;
  district_name: string;
  grievance_count: number;
  repeat_count: number;
  cohesion_score: number;
  is_emerging_alert: boolean;
}

export interface EmergingAlertItem {
  cluster_id: string;
  cluster_code: string;
  title_en: string;
  department_name: string;
  district_name: string;
  grievance_count: number;
  time_window_days: number;
  reason: string;
}

export interface InterventionPerformanceSummary {
  initiated: number;
  in_progress: number;
  completed: number;
  completion_rate_pct: number;
  avg_repeat_change_pct: number | null;
}

export interface DashboardOverviewResponse {
  provenance_notice: string;
  is_demo_data: boolean;
  kpis: KpiMetric[];
  trends: TrendPoint[];
  department_distribution: DepartmentDistributionItem[];
  district_concentration: DistrictConcentrationItem[];
  top_recurring_problems: RecurringProblemItem[];
  emerging_alerts: EmergingAlertItem[];
  intervention_performance: InterventionPerformanceSummary;
}

export interface GrievanceItem {
  id: string;
  complaint_code: string;
  department_id: string;
  department_name: string;
  district_id: string;
  district_name: string;
  category_id: string;
  category_name: string;
  subcategory_name: string;
  block_name: string;
  village_or_ward: string;
  scheme_code: string | null;
  service_type: string;
  language: string;
  redacted_description: string;
  redacted_remarks: string | null;
  pii_redacted_count: number;
  status: GrievanceStatus;
  is_repeat: boolean;
  is_reopened: boolean;
  repeat_type: RepeatType;
  citizen_hash: string;
  near_duplicate_of_id: string | null;
  similarity_score: number;
  cluster_id: string | null;
  cluster_code: string | null;
  grouping_explanation: string | null;
  registered_at: string;
  resolved_at: string | null;
  is_demo_data: boolean;
}

export interface GrievanceListResponse {
  items: GrievanceItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  is_demo_data: boolean;
}

export interface ClusterItem {
  id: string;
  cluster_code: string;
  title_en: string;
  title_hi: string;
  department_id: string;
  department_name: string;
  district_id: string;
  district_name: string;
  category_name: string;
  block_summary: string;
  scheme_code: string | null;
  grievance_count: number;
  repeat_count: number;
  unique_locality_count: number;
  time_window_days: number;
  first_seen_at: string;
  last_seen_at: string;
  cohesion_score: number;
  grouping_explanation: string;
  is_emerging_alert: boolean;
}

export interface EvidenceItemResponse {
  id: string;
  evidence_type: EvidenceType;
  summary: string;
  metric_value: string | null;
  source_reference: string;
}

export interface OfficerReviewResponse {
  id: string;
  reviewer_name: string;
  reviewer_role: string;
  decision: ReviewDecision;
  amended_description: string | null;
  justification: string;
  reviewed_at: string;
}

export interface RootCauseHypothesisResponse {
  id: string;
  cluster_id: string;
  cluster_code: string;
  cluster_title: string;
  department_id: string;
  department_name: string;
  district_id: string;
  district_name: string;
  hypothesis_title: string;
  hypothesis_description: string;
  root_cause_category: string;
  related_complaint_count: number;
  geographic_concentration: string;
  time_period_label: string;
  confidence_score: number;
  confidence_label: string;
  confidence_interpretation: string;
  verification_status: VerificationStatus;
  provenance_label: string;
  suggested_verification_steps: string[];
  evidence_items: EvidenceItemResponse[];
  reviews: OfficerReviewResponse[];
  is_demo_data: boolean;
  updated_at: string;
}

export interface RepeatBreakdownItem {
  repeat_type: RepeatType;
  label: string;
  description: string;
  count: number;
  share_pct: number;
}

export interface RepeatHotspotItem {
  district_name: string;
  department_name: string;
  block_name: string;
  scheme_code: string | null;
  total_count: number;
  repeat_count: number;
  reopened_count: number;
  duplicate_count: number;
  repeat_rate_pct: number;
}

export interface RepeatAnalyticsResponse {
  is_demo_data: boolean;
  caveat_notice: string;
  breakdown: RepeatBreakdownItem[];
  trends: TrendPoint[];
  hotspots: RepeatHotspotItem[];
  post_disposal_recurrence_count: number;
  post_intervention_recurrence_count: number;
}

export interface DistrictGeoFeature {
  district_id: string;
  code: string;
  name_en: string;
  name_hi: string;
  division: string;
  centroid_lat: number;
  centroid_lng: number;
  boundary_polygon: number[][] | null;
  total_grievances: number;
  repeat_grievances: number;
  repeat_rate_pct: number;
  active_clusters: number;
  verified_interventions: number;
  top_categories: Array<{ category: string; count: number }>;
  block_hotspots: Array<{ block: string; total: number; repeat: number }>;
}

export interface GeographicHotspotsResponse {
  is_demo_data: boolean;
  map_precision_disclaimer: string;
  districts: DistrictGeoFeature[];
}

export interface InterventionAssignmentResponse {
  id: string;
  assigned_to_name: string;
  assigned_to_role: string;
  due_date: string;
  assigned_at: string;
}

export interface InterventionUpdateResponse {
  id: string;
  updated_by_name: string;
  status: InterventionStatus;
  notes: string;
  evidence_reference: string | null;
  created_at: string;
}

export interface InterventionResponse {
  id: string;
  hypothesis_id: string;
  hypothesis_title: string;
  verification_status: VerificationStatus;
  department_id: string;
  department_name: string;
  district_id: string;
  district_name: string;
  title: string;
  problem_summary: string;
  recommended_action: string;
  priority: InterventionPriority;
  verification_process: string;
  expected_outcome: string;
  monitoring_period_days: number;
  status: InterventionStatus;
  baseline_repeat_count: number;
  post_repeat_count: number | null;
  repeat_change_pct: number | null;
  control_baseline_change_pct: number | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  assignments: InterventionAssignmentResponse[];
  updates: InterventionUpdateResponse[];
}

export interface ImpactRecord {
  intervention_id: string;
  title: string;
  department_name: string;
  district_name: string;
  status: InterventionStatus;
  baseline_repeat_count: number;
  post_repeat_count: number | null;
  change_pct: number | null;
  control_baseline_change_pct: number | null;
  days_elapsed: number;
  monitoring_period_days: number;
  evidence_summary: string;
  analytical_caveat: string;
}

export interface ImpactTrackerResponse {
  is_demo_data: boolean;
  causation_disclaimer: string;
  records: ImpactRecord[];
}

export interface ModelVersionResponse {
  id: string;
  version_tag: string;
  provider_name: string;
  embedding_method: string;
  clustering_method: string;
  classification_f1: number;
  duplicate_precision: number;
  cluster_silhouette: number;
  root_cause_acceptance_rate: number;
  notes: string;
  is_active: boolean;
  evaluated_at: string;
}

export interface DataImportJobResponse {
  id: string;
  filename: string;
  file_size_bytes: number;
  total_rows: number;
  valid_rows: number;
  rejected_rows: number;
  duplicate_rows: number;
  pii_fields_redacted: number;
  status: string;
  quality_report_json: Record<string, unknown>;
  created_at: string;
}

export interface AuditLogResponse {
  id: string;
  actor_username: string;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string;
  details_json: Record<string, unknown>;
  created_at: string;
}
