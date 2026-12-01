"""Executive Intelligence Dashboard endpoint."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.models.domain import User
from app.schemas.api import DashboardOverviewResponse
from app.services.analytics_service import get_dashboard_overview
from app.services.auth_service import resolve_scope_filters


router = APIRouter(tags=["Executive Dashboard"])


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse)
def dashboard_overview(
    department_id: Optional[str] = Query(default=None),
    district_id: Optional[str] = Query(default=None),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    current_user: User = Depends(require_permission("dashboard:read")),
    db: Session = Depends(get_db),
) -> DashboardOverviewResponse:
    eff_dept, eff_dist = resolve_scope_filters(
        current_user, department_id, district_id
    )
    return get_dashboard_overview(
        db,
        department_id=eff_dept,
        district_id=eff_dist,
        date_from=date_from,
        date_to=date_to,
    )
