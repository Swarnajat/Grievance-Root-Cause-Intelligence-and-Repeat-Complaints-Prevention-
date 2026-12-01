"""Versioned v1 API router aggregator."""

from fastapi import APIRouter, Depends

from app.api.deps import enforce_rate_limit
from app.api.v1 import (
    analytics,
    audit,
    auth,
    clusters,
    dashboard,
    data_management,
    grievances,
    interventions,
    root_causes,
)


api_v1_router = APIRouter(dependencies=[Depends(enforce_rate_limit)])
api_v1_router.include_router(auth.router)
api_v1_router.include_router(dashboard.router)
api_v1_router.include_router(grievances.router)
api_v1_router.include_router(clusters.router)
api_v1_router.include_router(root_causes.router)
api_v1_router.include_router(interventions.router)
api_v1_router.include_router(analytics.router)
api_v1_router.include_router(data_management.router)
api_v1_router.include_router(audit.router)
