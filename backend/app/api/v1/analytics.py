"""Repeat-complaint, geospatial hotspot, and intervention impact analytics endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.models.domain import User
from app.schemas.api import (
    GeographicHotspotsResponse,
    ImpactTrackerResponse,
    RepeatAnalyticsResponse,
)
from app.services.analytics_service import (
    get_geographic_hotspots,
    get_impact_tracker,
    get_repeat_analytics,
)
from app.services.auth_service import resolve_scope_filters


router = APIRouter(tags=["Analytics"])


@router.get("/analytics/repeat-complaints", response_model=RepeatAnalyticsResponse)
def repeat_complaints_analytics(
    department_id: Optional[str] = Query(default=None),
    district_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> RepeatAnalyticsResponse:
    eff_dept, eff_dist = resolve_scope_filters(
        current_user, department_id, district_id
    )
    return get_repeat_analytics(db, department_id=eff_dept, district_id=eff_dist)


@router.get("/analytics/geographic-hotspots", response_model=GeographicHotspotsResponse)
def geographic_hotspots_analytics(
    department_id: Optional[str] = Query(default=None),
    district_id: Optional[str] = Query(default=None),
    category_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> GeographicHotspotsResponse:
    eff_dept, eff_dist = resolve_scope_filters(
        current_user, department_id, district_id
    )
    return get_geographic_hotspots(
        db,
        department_id=eff_dept,
        district_id=eff_dist,
        category_id=category_id,
    )


@router.get("/analytics/impact-tracker", response_model=ImpactTrackerResponse)
def intervention_impact_analytics(
    department_id: Optional[str] = Query(default=None),
    district_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> ImpactTrackerResponse:
    eff_dept, eff_dist = resolve_scope_filters(
        current_user, department_id, district_id
    )
    return get_impact_tracker(db, department_id=eff_dept, district_id=eff_dist)
