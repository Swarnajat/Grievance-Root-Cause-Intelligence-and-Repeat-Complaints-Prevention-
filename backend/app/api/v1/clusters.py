"""Grievance Clusters endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_permission
from app.core.database import get_db
from app.models.domain import Grievance, GrievanceCluster, User
from app.schemas.api import ClusterDetailResponse, ClusterItem, GrievanceItem
from app.services.auth_service import enforce_entity_scope, resolve_scope_filters


router = APIRouter(tags=["Clusters"])


def _to_cluster_item(c: GrievanceCluster) -> ClusterItem:
    return ClusterItem(
        id=c.id,
        cluster_code=c.cluster_code,
        title_en=c.title_en,
        title_hi=c.title_hi,
        department_id=c.department_id,
        department_name=c.department.name_en,
        district_id=c.district_id,
        district_name=c.district.name_en,
        category_name=c.category.category_name,
        block_summary=c.block_summary,
        scheme_code=c.scheme_code,
        grievance_count=c.grievance_count,
        repeat_count=c.repeat_count,
        unique_locality_count=c.unique_locality_count,
        time_window_days=c.time_window_days,
        first_seen_at=c.first_seen_at,
        last_seen_at=c.last_seen_at,
        cohesion_score=c.cohesion_score,
        grouping_explanation=c.grouping_explanation,
        is_emerging_alert=c.is_emerging_alert,
    )


@router.get("/clusters", response_model=List[ClusterItem])
def list_clusters(
    department_id: Optional[str] = Query(default=None),
    district_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("clusters:read")),
    db: Session = Depends(get_db),
) -> List[ClusterItem]:
    eff_dept, eff_dist = resolve_scope_filters(
        current_user, department_id, district_id
    )
    stmt = (
        select(GrievanceCluster)
        .options(
            joinedload(GrievanceCluster.department),
            joinedload(GrievanceCluster.district),
            joinedload(GrievanceCluster.category),
        )
        .order_by(GrievanceCluster.grievance_count.desc())
    )
    if eff_dept:
        stmt = stmt.where(GrievanceCluster.department_id == eff_dept)
    if eff_dist:
        stmt = stmt.where(GrievanceCluster.district_id == eff_dist)

    return [_to_cluster_item(c) for c in db.scalars(stmt).all()]


@router.get("/clusters/{cluster_id}", response_model=ClusterDetailResponse)
def get_cluster_detail(
    cluster_id: str,
    current_user: User = Depends(require_permission("clusters:read")),
    db: Session = Depends(get_db),
) -> ClusterDetailResponse:
    cluster = db.scalar(
        select(GrievanceCluster)
        .options(
            joinedload(GrievanceCluster.department),
            joinedload(GrievanceCluster.district),
            joinedload(GrievanceCluster.category),
        )
        .where(GrievanceCluster.id == cluster_id)
    )
    if not cluster:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cluster not found.")
    if not enforce_entity_scope(current_user, cluster.department_id, cluster.district_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access outside authorised scope.")

    samples = list(
        db.scalars(
            select(Grievance)
            .options(
                joinedload(Grievance.department),
                joinedload(Grievance.district),
                joinedload(Grievance.category),
            )
            .where(Grievance.cluster_id == cluster.id, Grievance.is_deleted.is_(False))
            .order_by(Grievance.registered_at.desc())
            .limit(12)
        ).all()
    )

    base = _to_cluster_item(cluster)
    return ClusterDetailResponse(
        **base.model_dump(),
        sample_grievances=[
            GrievanceItem(
                id=g.id,
                complaint_code=g.complaint_code,
                department_id=g.department_id,
                department_name=g.department.name_en,
                district_id=g.district_id,
                district_name=g.district.name_en,
                category_id=g.category_id,
                category_name=g.category.category_name,
                subcategory_name=g.category.subcategory_name,
                block_name=g.block_name,
                village_or_ward=g.village_or_ward,
                scheme_code=g.scheme_code,
                service_type=g.service_type,
                language=g.language,
                redacted_description=g.redacted_description,
                redacted_remarks=g.redacted_remarks,
                pii_redacted_count=g.pii_redacted_count,
                status=g.status,
                is_repeat=g.is_repeat,
                is_reopened=g.is_reopened,
                repeat_type=g.repeat_type,
                citizen_hash=g.citizen_hash,
                near_duplicate_of_id=g.near_duplicate_of_id,
                similarity_score=g.similarity_score,
                cluster_id=g.cluster_id,
                cluster_code=cluster.cluster_code,
                grouping_explanation=cluster.grouping_explanation,
                registered_at=g.registered_at,
                resolved_at=g.resolved_at,
                is_demo_data=g.is_demo_data,
            )
            for g in samples
        ],
    )
