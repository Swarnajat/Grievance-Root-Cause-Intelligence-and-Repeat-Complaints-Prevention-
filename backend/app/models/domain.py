"""Normalised relational schema for JAN-DRISHTI AI."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SqlEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class RoleName(str, Enum):
    STATE_ADMIN = "state_admin"
    DEPARTMENT_OFFICER = "department_officer"
    DISTRICT_OFFICER = "district_officer"
    DATA_ANALYST = "data_analyst"
    AUDITOR = "auditor"


class GrievanceStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    REOPENED = "reopened"
    CLOSED = "closed"


class RepeatType(str, Enum):
    FIRST_TIME = "first_time"
    DUPLICATE_SUBMISSION = "duplicate_submission"
    LEGITIMATE_REPEAT = "legitimate_repeat"
    REOPENED_GRIEVANCE = "reopened_grievance"
    MULTI_CITIZEN_CLUSTER = "multi_citizen_cluster"


class VerificationStatus(str, Enum):
    AI_GENERATED = "ai_generated"
    PENDING_VERIFICATION = "pending_verification"
    VERIFIED_BY_OFFICER = "verified_by_officer"
    REJECTED_AFTER_REVIEW = "rejected_after_review"
    AMENDED_BY_OFFICER = "amended_by_officer"


class EvidenceType(str, Enum):
    SUPPORTING = "supporting"
    CONTRADICTORY = "contradictory"
    MISSING = "missing"


class ReviewDecision(str, Enum):
    ACCEPT = "accept"
    REJECT = "reject"
    AMEND = "amend"


class InterventionPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class InterventionStatus(str, Enum):
    RECOMMENDED = "recommended"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[RoleName] = mapped_column(
        SqlEnum(RoleName, native_enum=False), unique=True, nullable=False
    )
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)

    users: Mapped[List["User"]] = relationship(back_populates="role")
    role_permissions: Mapped[List["RolePermission"]] = relationship(
        back_populates="role", cascade="all, delete-orphan"
    )


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    __table_args__ = (
        UniqueConstraint("role_id", "permission_id", name="uq_role_permission"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    role_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False
    )
    permission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("permissions.id", ondelete="CASCADE"), nullable=False
    )

    role: Mapped["Role"] = relationship(back_populates="role_permissions")
    permission: Mapped["Permission"] = relationship()


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(140), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(180), nullable=False)


class District(Base):
    __tablename__ = "districts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(100), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(120), nullable=False)
    division: Mapped[str] = mapped_column(String(100), nullable=False)
    centroid_lat: Mapped[float] = mapped_column(Float, nullable=False)
    centroid_lng: Mapped[float] = mapped_column(Float, nullable=False)
    # Illustrative boundary coordinates (PostGIS Geometry column used in production Postgres)
    boundary_polygon: Mapped[Optional[List[List[float]]]] = mapped_column(
        JSON, nullable=True
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(140), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("roles.id"), nullable=False
    )
    department_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("departments.id"), nullable=True
    )
    district_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("districts.id"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    role: Mapped["Role"] = relationship(back_populates="users")
    department: Mapped[Optional["Department"]] = relationship()
    district: Mapped[Optional["District"]] = relationship()


class GrievanceCategory(Base):
    __tablename__ = "grievance_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    department_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("departments.id"), nullable=False, index=True
    )
    category_name: Mapped[str] = mapped_column(String(120), nullable=False)
    subcategory_name: Mapped[str] = mapped_column(String(120), nullable=False)
    service_standard_days: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    keywords_en: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    keywords_hi: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    department: Mapped["Department"] = relationship()


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    version_tag: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    provider_name: Mapped[str] = mapped_column(String(80), nullable=False)
    embedding_method: Mapped[str] = mapped_column(String(120), nullable=False)
    clustering_method: Mapped[str] = mapped_column(String(120), nullable=False)
    classification_f1: Mapped[float] = mapped_column(Float, nullable=False)
    duplicate_precision: Mapped[float] = mapped_column(Float, nullable=False)
    cluster_silhouette: Mapped[float] = mapped_column(Float, nullable=False)
    root_cause_acceptance_rate: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class GrievanceCluster(Base):
    __tablename__ = "grievance_clusters"
    __table_args__ = (
        Index("ix_cluster_dept_dist", "department_id", "district_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    cluster_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(240), nullable=False)
    department_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("departments.id"), nullable=False
    )
    district_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("districts.id"), nullable=False
    )
    category_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("grievance_categories.id"), nullable=False
    )
    block_summary: Mapped[str] = mapped_column(String(180), nullable=False)
    scheme_code: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    grievance_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    repeat_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unique_locality_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    time_window_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cohesion_score: Mapped[float] = mapped_column(Float, default=0.75, nullable=False)
    grouping_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    is_emerging_alert: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    model_version_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("model_versions.id"), nullable=True
    )

    department: Mapped["Department"] = relationship()
    district: Mapped["District"] = relationship()
    category: Mapped["GrievanceCategory"] = relationship()


class Grievance(Base):
    __tablename__ = "grievances"
    __table_args__ = (
        Index("ix_griev_dept_dist_date", "department_id", "district_id", "registered_at"),
        Index("ix_griev_repeat_status", "repeat_type", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    complaint_code: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False, index=True
    )
    department_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("departments.id"), nullable=False
    )
    district_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("districts.id"), nullable=False
    )
    category_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("grievance_categories.id"), nullable=False
    )
    block_name: Mapped[str] = mapped_column(String(100), nullable=False)
    village_or_ward: Mapped[str] = mapped_column(String(120), nullable=False)
    scheme_code: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    service_type: Mapped[str] = mapped_column(String(120), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False)  # hi | en | hinglish
    redacted_description: Mapped[str] = mapped_column(Text, nullable=False)
    redacted_remarks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pii_redacted_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[GrievanceStatus] = mapped_column(
        SqlEnum(GrievanceStatus, native_enum=False), nullable=False
    )
    is_repeat: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_reopened: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    repeat_type: Mapped[RepeatType] = mapped_column(
        SqlEnum(RepeatType, native_enum=False),
        default=RepeatType.FIRST_TIME,
        nullable=False,
    )
    citizen_hash: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    near_duplicate_of_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("grievances.id"), nullable=True
    )
    similarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cluster_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("grievance_clusters.id"), nullable=True, index=True
    )
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    department: Mapped["Department"] = relationship()
    district: Mapped["District"] = relationship()
    category: Mapped["GrievanceCategory"] = relationship()
    cluster: Mapped[Optional["GrievanceCluster"]] = relationship()


class RootCauseHypothesis(Base):
    __tablename__ = "root_cause_hypotheses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    cluster_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("grievance_clusters.id"), nullable=False, index=True
    )
    hypothesis_title: Mapped[str] = mapped_column(String(200), nullable=False)
    hypothesis_description: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause_category: Mapped[str] = mapped_column(String(100), nullable=False)
    related_complaint_count: Mapped[int] = mapped_column(Integer, nullable=False)
    geographic_concentration: Mapped[str] = mapped_column(String(200), nullable=False)
    time_period_label: Mapped[str] = mapped_column(String(100), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_label: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence_interpretation: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        SqlEnum(VerificationStatus, native_enum=False),
        default=VerificationStatus.PENDING_VERIFICATION,
        nullable=False,
        index=True,
    )
    suggested_verification_steps: Mapped[List[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    provenance_label: Mapped[str] = mapped_column(
        String(80), default="AI-generated hypothesis", nullable=False
    )
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    cluster: Mapped["GrievanceCluster"] = relationship()
    evidence_items: Mapped[List["ClusterEvidence"]] = relationship(
        back_populates="hypothesis", cascade="all, delete-orphan"
    )
    reviews: Mapped[List["OfficerReview"]] = relationship(
        back_populates="hypothesis", cascade="all, delete-orphan"
    )


class ClusterEvidence(Base):
    __tablename__ = "cluster_evidence"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    hypothesis_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("root_cause_hypotheses.id", ondelete="CASCADE"), nullable=False
    )
    evidence_type: Mapped[EvidenceType] = mapped_column(
        SqlEnum(EvidenceType, native_enum=False), nullable=False
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    metric_value: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    source_reference: Mapped[str] = mapped_column(String(160), nullable=False)

    hypothesis: Mapped["RootCauseHypothesis"] = relationship(back_populates="evidence_items")


class OfficerReview(Base):
    __tablename__ = "officer_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    hypothesis_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("root_cause_hypotheses.id", ondelete="CASCADE"), nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    decision: Mapped[ReviewDecision] = mapped_column(
        SqlEnum(ReviewDecision, native_enum=False), nullable=False
    )
    amended_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    justification: Mapped[str] = mapped_column(Text, nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    hypothesis: Mapped["RootCauseHypothesis"] = relationship(back_populates="reviews")
    reviewer: Mapped["User"] = relationship()


class Intervention(Base):
    __tablename__ = "interventions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    hypothesis_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("root_cause_hypotheses.id"), nullable=False, index=True
    )
    department_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("departments.id"), nullable=False, index=True
    )
    district_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("districts.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    problem_summary: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[InterventionPriority] = mapped_column(
        SqlEnum(InterventionPriority, native_enum=False), nullable=False
    )
    verification_process: Mapped[str] = mapped_column(Text, nullable=False)
    expected_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    monitoring_period_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    status: Mapped[InterventionStatus] = mapped_column(
        SqlEnum(InterventionStatus, native_enum=False),
        default=InterventionStatus.RECOMMENDED,
        nullable=False,
        index=True,
    )
    baseline_repeat_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    post_repeat_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    control_baseline_change_pct: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    hypothesis: Mapped["RootCauseHypothesis"] = relationship()
    department: Mapped["Department"] = relationship()
    district: Mapped["District"] = relationship()
    assignments: Mapped[List["InterventionAssignment"]] = relationship(
        back_populates="intervention", cascade="all, delete-orphan"
    )
    updates: Mapped[List["InterventionUpdate"]] = relationship(
        back_populates="intervention", cascade="all, delete-orphan"
    )


class InterventionAssignment(Base):
    __tablename__ = "intervention_assignments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    intervention_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interventions.id", ondelete="CASCADE"), nullable=False
    )
    assigned_to_name: Mapped[str] = mapped_column(String(120), nullable=False)
    assigned_to_role: Mapped[str] = mapped_column(String(100), nullable=False)
    assigned_by_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    intervention: Mapped["Intervention"] = relationship(back_populates="assignments")


class InterventionUpdate(Base):
    __tablename__ = "intervention_updates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    intervention_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interventions.id", ondelete="CASCADE"), nullable=False
    )
    updated_by_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    status: Mapped[InterventionStatus] = mapped_column(
        SqlEnum(InterventionStatus, native_enum=False), nullable=False
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_reference: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    intervention: Mapped["Intervention"] = relationship(back_populates="updates")
    updated_by: Mapped["User"] = relationship()


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    actor_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    actor_username: Mapped[str] = mapped_column(String(80), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(50), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(80), nullable=False)
    details_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )


class DataImportJob(Base):
    __tablename__ = "data_import_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    uploaded_by_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(180), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rejected_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pii_fields_redacted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="completed", nullable=False)
    quality_report_json: Mapped[Dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    uploaded_by: Mapped["User"] = relationship()
