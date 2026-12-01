"""Strict Pydantic v2 request and response schemas for JAN-DRISHTI AI."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.domain import (
    EvidenceType,
    GrievanceStatus,
    InterventionPriority,
    InterventionStatus,
    RepeatType,
    ReviewDecision,
    RoleName,
    VerificationStatus,
)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=6, max_length=128)


class UserProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    full_name: str
    email: str
    role: RoleName
    role_display_name: str
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    district_id: Optional[str] = None
    district_name: Optional[str] = None
    permissions: List[str] = Field(default_factory=list)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    csrf_token: str
    user: UserProfile
    demo_mode: bool = True


class ReferenceDepartment(BaseModel):
    id: str
    code: str
    name_en: str
    name_hi: str


class ReferenceDistrict(BaseModel):
    id: str
    code: str
    name_en: str
    name_hi: str
    division: str
    centroid_lat: float
    centroid_lng: float


class ReferenceCategory(BaseModel):
    id: str
    department_id: str
    category_name: str
    subcategory_name: str
    service_standard_days: int


class ReferenceDataResponse(BaseModel):
    departments: List[ReferenceDepartment]
    districts: List[ReferenceDistrict]
    categories: List[ReferenceCategory]
    demo_mode: bool = True


class KpiMetric(BaseModel):
    key: str
    label: str
    value: float | int
    unit: str
    delta_label: Optional[str] = None
    definition: str
    calculation_method: str
    provenance: str = "DEMO DATA"


class TrendPoint(BaseModel):
    period: str
    total_grievances: int
    repeat_grievances: int
    duplicate_grievances: int
    repeat_rate_pct: float


class DepartmentDistributionItem(BaseModel):
    department_id: str
    department_code: str
    department_name: str
    total_count: int
    repeat_count: int
    repeat_rate_pct: float


class DistrictConcentrationItem(BaseModel):
    district_id: str
    district_name: str
    division: str
    total_count: int
    repeat_count: int
    repeat_rate_pct: float
    open_clusters: int


class RecurringProblemItem(BaseModel):
    cluster_id: str
    cluster_code: str
    title_en: str
    title_hi: str
    department_name: str
    district_name: str
    grievance_count: int
    repeat_count: int
    cohesion_score: float
    is_emerging_alert: bool


class EmergingAlertItem(BaseModel):
    cluster_id: str
    cluster_code: str
    title_en: str
    department_name: str
    district_name: str
    grievance_count: int
    time_window_days: int
    reason: str


class InterventionPerformanceSummary(BaseModel):
    initiated: int
    in_progress: int
    completed: int
    completion_rate_pct: float
    avg_repeat_change_pct: Optional[float] = None


class DashboardOverviewResponse(BaseModel):
    provenance_notice: str
    is_demo_data: bool
    kpis: List[KpiMetric]
    trends: List[TrendPoint]
    department_distribution: List[DepartmentDistributionItem]
    district_concentration: List[DistrictConcentrationItem]
    top_recurring_problems: List[RecurringProblemItem]
    emerging_alerts: List[EmergingAlertItem]
    intervention_performance: InterventionPerformanceSummary


class GrievanceItem(BaseModel):
    id: str
    complaint_code: str
    department_id: str
    department_name: str
    district_id: str
    district_name: str
    category_id: str
    category_name: str
    subcategory_name: str
    block_name: str
    village_or_ward: str
    scheme_code: Optional[str] = None
    service_type: str
    language: str
    redacted_description: str
    redacted_remarks: Optional[str] = None
    pii_redacted_count: int
    status: GrievanceStatus
    is_repeat: bool
    is_reopened: bool
    repeat_type: RepeatType
    citizen_hash: str
    near_duplicate_of_id: Optional[str] = None
    similarity_score: float
    cluster_id: Optional[str] = None
    cluster_code: Optional[str] = None
    grouping_explanation: Optional[str] = None
    registered_at: datetime
    resolved_at: Optional[datetime] = None
    is_demo_data: bool


class GrievanceListResponse(BaseModel):
    items: List[GrievanceItem]
    total: int
    page: int
    page_size: int
    total_pages: int
    is_demo_data: bool


class ClusterItem(BaseModel):
    id: str
    cluster_code: str
    title_en: str
    title_hi: str
    department_id: str
    department_name: str
    district_id: str
    district_name: str
    category_name: str
    block_summary: str
    scheme_code: Optional[str] = None
    grievance_count: int
    repeat_count: int
    unique_locality_count: int
    time_window_days: int
    first_seen_at: datetime
    last_seen_at: datetime
    cohesion_score: float
    grouping_explanation: str
    is_emerging_alert: bool


class ClusterDetailResponse(ClusterItem):
    sample_grievances: List[GrievanceItem]


class EvidenceItemResponse(BaseModel):
    id: str
    evidence_type: EvidenceType
    summary: str
    metric_value: Optional[str] = None
    source_reference: str


class OfficerReviewResponse(BaseModel):
    id: str
    reviewer_name: str
    reviewer_role: str
    decision: ReviewDecision
    amended_description: Optional[str] = None
    justification: str
    reviewed_at: datetime


class RootCauseHypothesisResponse(BaseModel):
    id: str
    cluster_id: str
    cluster_code: str
    cluster_title: str
    department_id: str
    department_name: str
    district_id: str
    district_name: str
    hypothesis_title: str
    hypothesis_description: str
    root_cause_category: str
    related_complaint_count: int
    geographic_concentration: str
    time_period_label: str
    confidence_score: float
    confidence_label: str
    confidence_interpretation: str
    verification_status: VerificationStatus
    provenance_label: str
    suggested_verification_steps: List[str]
    evidence_items: List[EvidenceItemResponse]
    reviews: List[OfficerReviewResponse]
    is_demo_data: bool
    updated_at: datetime


class HypothesisReviewRequest(BaseModel):
    decision: ReviewDecision
    justification: str = Field(..., min_length=10, max_length=1000)
    amended_description: Optional[str] = Field(default=None, max_length=1500)


class RepeatBreakdownItem(BaseModel):
    repeat_type: RepeatType
    label: str
    description: str
    count: int
    share_pct: float


class RepeatHotspotItem(BaseModel):
    district_name: str
    department_name: str
    block_name: str
    scheme_code: Optional[str] = None
    total_count: int
    repeat_count: int
    reopened_count: int
    duplicate_count: int
    repeat_rate_pct: float


class RepeatAnalyticsResponse(BaseModel):
    is_demo_data: bool
    caveat_notice: str
    breakdown: List[RepeatBreakdownItem]
    trends: List[TrendPoint]
    hotspots: List[RepeatHotspotItem]
    post_disposal_recurrence_count: int
    post_intervention_recurrence_count: int


class DistrictGeoFeature(BaseModel):
    district_id: str
    code: str
    name_en: str
    name_hi: str
    division: str
    centroid_lat: float
    centroid_lng: float
    boundary_polygon: Optional[List[List[float]]] = None
    total_grievances: int
    repeat_grievances: int
    repeat_rate_pct: float
    active_clusters: int
    verified_interventions: int
    top_categories: List[Dict[str, Any]]
    block_hotspots: List[Dict[str, Any]]


class GeographicHotspotsResponse(BaseModel):
    is_demo_data: bool
    map_precision_disclaimer: str
    districts: List[DistrictGeoFeature]


class InterventionAssignmentResponse(BaseModel):
    id: str
    assigned_to_name: str
    assigned_to_role: str
    due_date: datetime
    assigned_at: datetime


class InterventionUpdateResponse(BaseModel):
    id: str
    updated_by_name: str
    status: InterventionStatus
    notes: str
    evidence_reference: Optional[str] = None
    created_at: datetime


class InterventionResponse(BaseModel):
    id: str
    hypothesis_id: str
    hypothesis_title: str
    verification_status: VerificationStatus
    department_id: str
    department_name: str
    district_id: str
    district_name: str
    title: str
    problem_summary: str
    recommended_action: str
    priority: InterventionPriority
    verification_process: str
    expected_outcome: str
    monitoring_period_days: int
    status: InterventionStatus
    baseline_repeat_count: int
    post_repeat_count: Optional[int] = None
    repeat_change_pct: Optional[float] = None
    control_baseline_change_pct: Optional[float] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    assignments: List[InterventionAssignmentResponse]
    updates: List[InterventionUpdateResponse]


class CreateInterventionRequest(BaseModel):
    hypothesis_id: str
    title: str = Field(..., min_length=5, max_length=200)
    problem_summary: str = Field(..., min_length=10, max_length=1500)
    recommended_action: str = Field(..., min_length=10, max_length=1500)
    priority: InterventionPriority
    verification_process: str = Field(..., min_length=10, max_length=1000)
    expected_outcome: str = Field(..., min_length=10, max_length=1000)
    monitoring_period_days: int = Field(default=30, ge=7, le=180)


class UpdateInterventionRequest(BaseModel):
    status: Optional[InterventionStatus] = None
    notes: str = Field(..., min_length=5, max_length=1000)
    evidence_reference: Optional[str] = Field(default=None, max_length=240)
    assigned_to_name: Optional[str] = Field(default=None, min_length=3, max_length=120)
    assigned_to_role: Optional[str] = Field(default=None, min_length=3, max_length=100)
    due_date: Optional[datetime] = None
    post_repeat_count: Optional[int] = Field(default=None, ge=0)


class ImpactRecord(BaseModel):
    intervention_id: str
    title: str
    department_name: str
    district_name: str
    status: InterventionStatus
    baseline_repeat_count: int
    post_repeat_count: Optional[int] = None
    change_pct: Optional[float] = None
    control_baseline_change_pct: Optional[float] = None
    days_elapsed: int
    monitoring_period_days: int
    evidence_summary: str
    analytical_caveat: str


class ImpactTrackerResponse(BaseModel):
    is_demo_data: bool
    causation_disclaimer: str
    records: List[ImpactRecord]


class ModelVersionResponse(BaseModel):
    id: str
    version_tag: str
    provider_name: str
    embedding_method: str
    clustering_method: str
    classification_f1: float
    duplicate_precision: float
    cluster_silhouette: float
    root_cause_acceptance_rate: float
    notes: str
    is_active: bool
    evaluated_at: datetime


class DataImportJobResponse(BaseModel):
    id: str
    filename: str
    file_size_bytes: int
    total_rows: int
    valid_rows: int
    rejected_rows: int
    duplicate_rows: int
    pii_fields_redacted: int
    status: str
    quality_report_json: Dict[str, Any]
    created_at: datetime


class AuditLogResponse(BaseModel):
    id: str
    actor_username: str
    actor_role: str
    action: str
    entity_type: str
    entity_id: str
    details_json: Dict[str, Any]
    created_at: datetime
