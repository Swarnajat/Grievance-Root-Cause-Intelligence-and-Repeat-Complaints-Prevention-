"""Preventive Intervention recommendations and workflow endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_permission
from app.core.database import get_db
from app.models.domain import (
    GrievanceCluster,
    Intervention,
    InterventionStatus,
    InterventionUpdate,
    RootCauseHypothesis,
    User,
)
from app.schemas.api import (
    CreateInterventionRequest,
    InterventionAssignmentResponse,
    InterventionResponse,
    InterventionUpdateResponse,
    UpdateInterventionRequest,
)
from app.services.auth_service import enforce_entity_scope, resolve_scope_filters
from app.services.governance_service import create_intervention, update_intervention


router = APIRouter(tags=["Preventive Interventions"])


def _to_intervention_response(iv: Intervention) -> InterventionResponse:
    repeat_change = None
    if iv.baseline_repeat_count > 0 and iv.post_repeat_count is not None:
        repeat_change = round(
            ((iv.post_repeat_count - iv.baseline_repeat_count) / iv.baseline_repeat_count)
            * 100,
            1,
        )

    return InterventionResponse(
        id=iv.id,
        hypothesis_id=iv.hypothesis_id,
        hypothesis_title=iv.hypothesis.hypothesis_title,
        verification_status=iv.hypothesis.verification_status,
        department_id=iv.department_id,
        department_name=iv.department.name_en,
        district_id=iv.district_id,
        district_name=iv.district.name_en,
        title=iv.title,
        problem_summary=iv.problem_summary,
        recommended_action=iv.recommended_action,
        priority=iv.priority,
        verification_process=iv.verification_process,
        expected_outcome=iv.expected_outcome,
        monitoring_period_days=iv.monitoring_period_days,
        status=iv.status,
        baseline_repeat_count=iv.baseline_repeat_count,
        post_repeat_count=iv.post_repeat_count,
        repeat_change_pct=repeat_change,
        control_baseline_change_pct=iv.control_baseline_change_pct,
        created_at=iv.created_at,
        started_at=iv.started_at,
        completed_at=iv.completed_at,
        assignments=[
            InterventionAssignmentResponse(
                id=a.id,
                assigned_to_name=a.assigned_to_name,
                assigned_to_role=a.assigned_to_role,
                due_date=a.due_date,
                assigned_at=a.assigned_at,
            )
            for a in sorted(iv.assignments, key=lambda x: x.assigned_at, reverse=True)
        ],
        updates=[
            InterventionUpdateResponse(
                id=u.id,
                updated_by_name=u.updated_by.full_name,
                status=u.status,
                notes=u.notes,
                evidence_reference=u.evidence_reference,
                created_at=u.created_at,
            )
            for u in sorted(iv.updates, key=lambda x: x.created_at, reverse=True)
        ],
    )


def _load_intervention(db: Session, intervention_id: str) -> Intervention:
    iv = db.scalar(
        select(Intervention)
        .options(
            joinedload(Intervention.hypothesis),
            joinedload(Intervention.department),
            joinedload(Intervention.district),
            joinedload(Intervention.assignments),
            joinedload(Intervention.updates).joinedload(InterventionUpdate.updated_by),
        )
        .where(Intervention.id == intervention_id)
    )
    if not iv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found."
        )
    return iv


@router.get("/interventions", response_model=List[InterventionResponse])
def list_interventions(
    department_id: Optional[str] = Query(default=None),
    district_id: Optional[str] = Query(default=None),
    status_filter: Optional[InterventionStatus] = Query(default=None, alias="status"),
    current_user: User = Depends(require_permission("interventions:read")),
    db: Session = Depends(get_db),
) -> List[InterventionResponse]:
    eff_dept, eff_dist = resolve_scope_filters(
        current_user, department_id, district_id
    )
    stmt = (
        select(Intervention)
        .options(
            joinedload(Intervention.hypothesis),
            joinedload(Intervention.department),
            joinedload(Intervention.district),
            joinedload(Intervention.assignments),
            joinedload(Intervention.updates).joinedload(InterventionUpdate.updated_by),
        )
        .order_by(Intervention.created_at.desc())
    )
    if eff_dept:
        stmt = stmt.where(Intervention.department_id == eff_dept)
    if eff_dist:
        stmt = stmt.where(Intervention.district_id == eff_dist)
    if status_filter:
        stmt = stmt.where(Intervention.status == status_filter)

    rows = list(db.scalars(stmt).unique().all())
    return [_to_intervention_response(iv) for iv in rows]


@router.post(
    "/interventions",
    response_model=InterventionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_intervention(
    payload: CreateInterventionRequest,
    current_user: User = Depends(require_permission("interventions:write")),
    db: Session = Depends(get_db),
) -> InterventionResponse:
    hyp = db.scalar(
        select(RootCauseHypothesis)
        .options(joinedload(RootCauseHypothesis.cluster))
        .where(RootCauseHypothesis.id == payload.hypothesis_id)
    )
    if not hyp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Linked root-cause hypothesis not found.",
        )
    if not enforce_entity_scope(
        current_user, hyp.cluster.department_id, hyp.cluster.district_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot create interventions outside your authorised scope.",
        )
    created = create_intervention(db, hypothesis=hyp, actor=current_user, payload=payload)
    reloaded = _load_intervention(db, created.id)
    return _to_intervention_response(reloaded)


@router.patch("/interventions/{intervention_id}", response_model=InterventionResponse)
def patch_intervention(
    intervention_id: str,
    payload: UpdateInterventionRequest,
    current_user: User = Depends(require_permission("interventions:write")),
    db: Session = Depends(get_db),
) -> InterventionResponse:
    iv = _load_intervention(db, intervention_id)
    if not enforce_entity_scope(current_user, iv.department_id, iv.district_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot modify interventions outside your authorised scope.",
        )
    updated = update_intervention(
        db, intervention=iv, actor=current_user, payload=payload
    )
    reloaded = _load_intervention(db, updated.id)
    return _to_intervention_response(reloaded)
