"""Root-Cause Intelligence Engine endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_permission
from app.core.database import get_db
from app.models.domain import (
    GrievanceCluster,
    OfficerReview,
    RootCauseHypothesis,
    User,
    VerificationStatus,
)
from app.schemas.api import (
    EvidenceItemResponse,
    HypothesisReviewRequest,
    OfficerReviewResponse,
    RootCauseHypothesisResponse,
)
from app.services.analytics_service import get_dashboard_overview
from app.services.auth_service import enforce_entity_scope, resolve_scope_filters
from app.services.governance_service import generate_markdown_report, review_hypothesis


router = APIRouter(tags=["Root-Cause Intelligence"])


def _to_hypothesis_response(h: RootCauseHypothesis) -> RootCauseHypothesisResponse:
    return RootCauseHypothesisResponse(
        id=h.id,
        cluster_id=h.cluster_id,
        cluster_code=h.cluster.cluster_code,
        cluster_title=h.cluster.title_en,
        department_id=h.cluster.department_id,
        department_name=h.cluster.department.name_en,
        district_id=h.cluster.district_id,
        district_name=h.cluster.district.name_en,
        hypothesis_title=h.hypothesis_title,
        hypothesis_description=h.hypothesis_description,
        root_cause_category=h.root_cause_category,
        related_complaint_count=h.related_complaint_count,
        geographic_concentration=h.geographic_concentration,
        time_period_label=h.time_period_label,
        confidence_score=h.confidence_score,
        confidence_label=h.confidence_label,
        confidence_interpretation=h.confidence_interpretation,
        verification_status=h.verification_status,
        provenance_label=h.provenance_label,
        suggested_verification_steps=h.suggested_verification_steps,
        evidence_items=[
            EvidenceItemResponse(
                id=e.id,
                evidence_type=e.evidence_type,
                summary=e.summary,
                metric_value=e.metric_value,
                source_reference=e.source_reference,
            )
            for e in h.evidence_items
        ],
        reviews=[
            OfficerReviewResponse(
                id=r.id,
                reviewer_name=r.reviewer.full_name,
                reviewer_role=r.reviewer.role.display_name,
                decision=r.decision,
                amended_description=r.amended_description,
                justification=r.justification,
                reviewed_at=r.reviewed_at,
            )
            for r in sorted(h.reviews, key=lambda rv: rv.reviewed_at, reverse=True)
        ],
        is_demo_data=h.is_demo_data,
        updated_at=h.updated_at,
    )


def _load_hypothesis(db: Session, hypothesis_id: str) -> RootCauseHypothesis:
    hyp = db.scalar(
        select(RootCauseHypothesis)
        .options(
            joinedload(RootCauseHypothesis.cluster).joinedload(GrievanceCluster.department),
            joinedload(RootCauseHypothesis.cluster).joinedload(GrievanceCluster.district),
            joinedload(RootCauseHypothesis.evidence_items),
            joinedload(RootCauseHypothesis.reviews).joinedload(OfficerReview.reviewer).joinedload(User.role),
        )
        .where(RootCauseHypothesis.id == hypothesis_id)
    )
    if not hyp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Root-cause hypothesis not found.",
        )
    return hyp


@router.get("/root-causes", response_model=List[RootCauseHypothesisResponse])
def list_root_causes(
    department_id: Optional[str] = Query(default=None),
    district_id: Optional[str] = Query(default=None),
    verification_status: Optional[VerificationStatus] = Query(default=None),
    cluster_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("root_cause:read")),
    db: Session = Depends(get_db),
) -> List[RootCauseHypothesisResponse]:
    eff_dept, eff_dist = resolve_scope_filters(
        current_user, department_id, district_id
    )
    stmt = (
        select(RootCauseHypothesis)
        .join(GrievanceCluster, GrievanceCluster.id == RootCauseHypothesis.cluster_id)
        .options(
            joinedload(RootCauseHypothesis.cluster).joinedload(GrievanceCluster.department),
            joinedload(RootCauseHypothesis.cluster).joinedload(GrievanceCluster.district),
            joinedload(RootCauseHypothesis.evidence_items),
            joinedload(RootCauseHypothesis.reviews).joinedload(OfficerReview.reviewer).joinedload(User.role),
        )
        .order_by(
            RootCauseHypothesis.related_complaint_count.desc(),
            RootCauseHypothesis.confidence_score.desc(),
        )
    )
    if eff_dept:
        stmt = stmt.where(GrievanceCluster.department_id == eff_dept)
    if eff_dist:
        stmt = stmt.where(GrievanceCluster.district_id == eff_dist)
    if verification_status:
        stmt = stmt.where(RootCauseHypothesis.verification_status == verification_status)
    if cluster_id:
        stmt = stmt.where(RootCauseHypothesis.cluster_id == cluster_id)

    rows = list(db.scalars(stmt).unique().all())
    return [_to_hypothesis_response(h) for h in rows]


@router.post("/root-causes/{hypothesis_id}/review", response_model=RootCauseHypothesisResponse)
def submit_hypothesis_review(
    hypothesis_id: str,
    payload: HypothesisReviewRequest,
    current_user: User = Depends(require_permission("root_cause:review")),
    db: Session = Depends(get_db),
) -> RootCauseHypothesisResponse:
    hyp = _load_hypothesis(db, hypothesis_id)
    if not enforce_entity_scope(
        current_user, hyp.cluster.department_id, hyp.cluster.district_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot review hypotheses outside your assigned department or district.",
        )
    try:
        updated = review_hypothesis(
            db, hypothesis=hyp, reviewer=current_user, payload=payload
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    reloaded = _load_hypothesis(db, updated.id)
    return _to_hypothesis_response(reloaded)


@router.get("/root-causes/{hypothesis_id}/report")
def export_hypothesis_report(
    hypothesis_id: str,
    current_user: User = Depends(require_permission("reports:export")),
    db: Session = Depends(get_db),
) -> Response:
    hyp = _load_hypothesis(db, hypothesis_id)
    if not enforce_entity_scope(
        current_user, hyp.cluster.department_id, hyp.cluster.district_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot export reports outside your authorised scope.",
        )

    overview = get_dashboard_overview(
        db,
        department_id=hyp.cluster.department_id,
        district_id=hyp.cluster.district_id,
    )
    kpi_map = {k.key: k.value for k in overview.kpis}
    md = generate_markdown_report(
        hypothesis=hyp,
        overview_summary=kpi_map,
        generated_by=f"{current_user.full_name} ({current_user.role.display_name})",
    )
    return Response(
        content=md,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="jan-drishti-report-{hyp.cluster.cluster_code}.md"'
        },
    )
