"""Grievance Intelligence Explorer endpoints."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_permission
from app.core.database import get_db
from app.models.domain import (
    Grievance,
    GrievanceStatus,
    RepeatType,
    User,
)
from app.schemas.api import GrievanceItem, GrievanceListResponse
from app.services.auth_service import resolve_scope_filters


router = APIRouter(tags=["Grievance Explorer"])


@router.get("/grievances", response_model=GrievanceListResponse)
def list_grievances(
    search: Optional[str] = Query(default=None, max_length=120),
    department_id: Optional[str] = Query(default=None),
    district_id: Optional[str] = Query(default=None),
    category_id: Optional[str] = Query(default=None),
    service_type: Optional[str] = Query(default=None),
    status_filter: Optional[GrievanceStatus] = Query(default=None, alias="status"),
    language: Optional[str] = Query(default=None),
    is_repeat: Optional[bool] = Query(default=None),
    repeat_type: Optional[RepeatType] = Query(default=None),
    cluster_id: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
    current_user: User = Depends(require_permission("grievances:read")),
    db: Session = Depends(get_db),
) -> GrievanceListResponse:
    eff_dept, eff_dist = resolve_scope_filters(
        current_user, department_id, district_id
    )

    stmt = (
        select(Grievance)
        .options(
            joinedload(Grievance.department),
            joinedload(Grievance.district),
            joinedload(Grievance.category),
            joinedload(Grievance.cluster),
        )
        .where(Grievance.is_deleted.is_(False))
    )
    count_stmt = select(func.count(Grievance.id)).where(Grievance.is_deleted.is_(False))

    def _filter(q):
        if eff_dept:
            q = q.where(Grievance.department_id == eff_dept)
        if eff_dist:
            q = q.where(Grievance.district_id == eff_dist)
        if category_id:
            q = q.where(Grievance.category_id == category_id)
        if service_type:
            q = q.where(Grievance.service_type == service_type)
        if status_filter:
            q = q.where(Grievance.status == status_filter)
        if language:
            q = q.where(Grievance.language == language)
        if is_repeat is not None:
            q = q.where(Grievance.is_repeat.is_(is_repeat))
        if repeat_type:
            q = q.where(Grievance.repeat_type == repeat_type)
        if cluster_id:
            q = q.where(Grievance.cluster_id == cluster_id)
        if date_from:
            q = q.where(Grievance.registered_at >= date_from)
        if date_to:
            q = q.where(Grievance.registered_at <= date_to)
        if search and search.strip():
            term = f"%{search.strip()}%"
            q = q.where(
                or_(
                    Grievance.complaint_code.ilike(term),
                    Grievance.redacted_description.ilike(term),
                    Grievance.village_or_ward.ilike(term),
                    Grievance.block_name.ilike(term),
                    Grievance.scheme_code.ilike(term),
                )
            )
        return q

    stmt = _filter(stmt).order_by(Grievance.registered_at.desc())
    count_stmt = _filter(count_stmt)

    total = int(db.scalar(count_stmt) or 0)
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size

    rows = list(db.scalars(stmt.offset(offset).limit(page_size)).all())
    items = [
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
            cluster_code=g.cluster.cluster_code if g.cluster else None,
            grouping_explanation=g.cluster.grouping_explanation if g.cluster else None,
            registered_at=g.registered_at,
            resolved_at=g.resolved_at,
            is_demo_data=g.is_demo_data,
        )
        for g in rows
    ]

    return GrievanceListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        is_demo_data=True,
    )
