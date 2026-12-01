"""Officer review, preventive interventions, audit trail, and analytical report export."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.domain import (
    AuditLog,
    Intervention,
    InterventionAssignment,
    InterventionStatus,
    InterventionUpdate,
    OfficerReview,
    ReviewDecision,
    RootCauseHypothesis,
    User,
    VerificationStatus,
)
from app.schemas.api import (
    CreateInterventionRequest,
    HypothesisReviewRequest,
    UpdateInterventionRequest,
)
from app.services.analytics_service import dashboard_cache


def record_audit_event(
    db: Session,
    *,
    actor: User,
    action: str,
    entity_type: str,
    entity_id: str,
    details: Dict[str, Any],
) -> AuditLog:
    """Append an immutable audit record."""
    entry = AuditLog(
        actor_id=actor.id,
        actor_username=actor.username,
        actor_role=actor.role.name.value,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details_json=details,
    )
    db.add(entry)
    return entry


def review_hypothesis(
    db: Session,
    *,
    hypothesis: RootCauseHypothesis,
    reviewer: User,
    payload: HypothesisReviewRequest,
) -> RootCauseHypothesis:
    """Record officer decision (accept, reject, amend) on an AI hypothesis with audit trail."""
    previous_status = hypothesis.verification_status.value

    if payload.decision == ReviewDecision.ACCEPT:
        hypothesis.verification_status = VerificationStatus.VERIFIED_BY_OFFICER
        hypothesis.provenance_label = "Verified by authorised officer"
    elif payload.decision == ReviewDecision.REJECT:
        hypothesis.verification_status = VerificationStatus.REJECTED_AFTER_REVIEW
        hypothesis.provenance_label = "Rejected after review"
    elif payload.decision == ReviewDecision.AMEND:
        if not payload.amended_description or len(payload.amended_description.strip()) < 10:
            raise ValueError(
                "Amended description (>= 10 characters) is required when amending a hypothesis."
            )
        hypothesis.hypothesis_description = payload.amended_description.strip()
        hypothesis.verification_status = VerificationStatus.VERIFIED_BY_OFFICER
        hypothesis.provenance_label = "Amended & verified by authorised officer"

    review = OfficerReview(
        hypothesis_id=hypothesis.id,
        reviewer_id=reviewer.id,
        decision=payload.decision,
        amended_description=payload.amended_description,
        justification=payload.justification.strip(),
    )
    db.add(review)

    record_audit_event(
        db,
        actor=reviewer,
        action=f"HYPOTHESIS_REVIEW_{payload.decision.value.upper()}",
        entity_type="root_cause_hypothesis",
        entity_id=hypothesis.id,
        details={
            "previous_status": previous_status,
            "new_status": hypothesis.verification_status.value,
            "justification": payload.justification.strip(),
        },
    )
    db.commit()
    db.refresh(hypothesis)
    dashboard_cache.invalidate_all()
    return hypothesis


def create_intervention(
    db: Session,
    *,
    hypothesis: RootCauseHypothesis,
    actor: User,
    payload: CreateInterventionRequest,
) -> Intervention:
    """Create a preventive intervention linked to a root-cause hypothesis."""
    intervention = Intervention(
        hypothesis_id=hypothesis.id,
        department_id=hypothesis.cluster.department_id,
        district_id=hypothesis.cluster.district_id,
        title=payload.title.strip(),
        problem_summary=payload.problem_summary.strip(),
        recommended_action=payload.recommended_action.strip(),
        priority=payload.priority,
        verification_process=payload.verification_process.strip(),
        expected_outcome=payload.expected_outcome.strip(),
        monitoring_period_days=payload.monitoring_period_days,
        status=InterventionStatus.RECOMMENDED,
        baseline_repeat_count=hypothesis.cluster.repeat_count,
    )
    db.add(intervention)
    db.flush()

    record_audit_event(
        db,
        actor=actor,
        action="INTERVENTION_CREATED",
        entity_type="intervention",
        entity_id=intervention.id,
        details={"hypothesis_id": hypothesis.id, "priority": payload.priority.value},
    )
    db.commit()
    db.refresh(intervention)
    dashboard_cache.invalidate_all()
    return intervention


def update_intervention(
    db: Session,
    *,
    intervention: Intervention,
    actor: User,
    payload: UpdateInterventionRequest,
) -> Intervention:
    """Update status, assignment, post-intervention count, or completion notes."""
    now = datetime.now(timezone.utc)
    previous_status = intervention.status.value

    if payload.status is not None:
        intervention.status = payload.status
        if payload.status == InterventionStatus.IN_PROGRESS and intervention.started_at is None:
            intervention.started_at = now
        if payload.status == InterventionStatus.COMPLETED:
            if intervention.started_at is None:
                intervention.started_at = now
            intervention.completed_at = now

    if payload.post_repeat_count is not None:
        intervention.post_repeat_count = payload.post_repeat_count

    if payload.assigned_to_name and payload.assigned_to_role:
        due = payload.due_date or now
        db.add(
            InterventionAssignment(
                intervention_id=intervention.id,
                assigned_to_name=payload.assigned_to_name.strip(),
                assigned_to_role=payload.assigned_to_role.strip(),
                assigned_by_id=actor.id,
                due_date=due,
            )
        )

    db.add(
        InterventionUpdate(
            intervention_id=intervention.id,
            updated_by_id=actor.id,
            status=intervention.status,
            notes=payload.notes.strip(),
            evidence_reference=payload.evidence_reference,
        )
    )

    record_audit_event(
        db,
        actor=actor,
        action="INTERVENTION_UPDATED",
        entity_type="intervention",
        entity_id=intervention.id,
        details={
            "previous_status": previous_status,
            "new_status": intervention.status.value,
            "assigned_to": payload.assigned_to_name,
            "post_repeat_count": payload.post_repeat_count,
        },
    )
    db.commit()
    db.refresh(intervention)
    dashboard_cache.invalidate_all()
    return intervention


def generate_markdown_report(
    *,
    hypothesis: Optional[RootCauseHypothesis],
    overview_summary: Dict[str, Any],
    generated_by: str,
) -> str:
    """Produce a structured, print-friendly Markdown analytical report."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# JAN-DRISHTI AI — Analytical Root-Cause & Prevention Report",
        "",
        f"- **Generated At:** {now_iso}",
        f"- **Generated By:** {generated_by}",
        "- **Data Provenance:** DEMONSTRATION DATA (Synthetic Madhya Pradesh CM Helpline 181 dataset)",
        "- **Governance Guardrail:** AI-generated hypotheses require departmental verification. No automated adverse action against citizens or officers.",
        "",
        "## 1. Executive Analytical Snapshot",
        f"- **Total Grievances Analysed:** {overview_summary.get('total_grievances', 0)}",
        f"- **Repeat Complaint Rate:** {overview_summary.get('repeat_rate', 0)}%",
        f"- **Potential Root-Cause Clusters:** {overview_summary.get('root_cause_clusters', 0)}",
        f"- **Awaiting Verification:** {overview_summary.get('awaiting_verification', 0)}",
        f"- **Preventive Interventions Initiated:** {overview_summary.get('interventions_initiated', 0)}",
        "",
    ]
    if hypothesis is not None:
        lines.extend(
            [
                "## 2. Root-Cause Hypothesis Case Brief",
                f"- **Hypothesis Title:** {hypothesis.hypothesis_title}",
                f"- **Provenance / Status:** {hypothesis.provenance_label} (`{hypothesis.verification_status.value}`)",
                f"- **Department & District:** {hypothesis.cluster.department.name_en} / {hypothesis.cluster.district.name_en}",
                f"- **Geographic Concentration:** {hypothesis.geographic_concentration}",
                f"- **Time Period:** {hypothesis.time_period_label}",
                f"- **Related Complaints:** {hypothesis.related_complaint_count}",
                f"- **Confidence:** {hypothesis.confidence_label} ({int(hypothesis.confidence_score * 100)}%) — {hypothesis.confidence_interpretation}",
                "",
                "### Analytical Summary",
                hypothesis.hypothesis_description,
                "",
                "### Evidence Ledger",
            ]
        )
        for ev in hypothesis.evidence_items:
            lines.append(
                f"- **[{ev.evidence_type.value.upper()}]** {ev.summary} *(Source: {ev.source_reference})*"
            )
        lines.extend(["", "### Suggested Departmental Verification Steps"])
        for idx, step in enumerate(hypothesis.suggested_verification_steps, start=1):
            lines.append(f"{idx}. {step}")

    return "\n".join(lines)
