"""Audit trail endpoint."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.models.domain import AuditLog, User
from app.schemas.api import AuditLogResponse


router = APIRouter(tags=["Audit Trail"])


@router.get("/audit-logs", response_model=List[AuditLogResponse])
def list_audit_logs(
    limit: int = Query(default=50, ge=5, le=200),
    _current_user: User = Depends(require_permission("audit:read")),
    db: Session = Depends(get_db),
) -> List[AuditLogResponse]:
    logs = db.scalars(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    ).all()
    return [
        AuditLogResponse(
            id=log.id,
            actor_username=log.actor_username,
            actor_role=log.actor_role,
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            details_json=log.details_json,
            created_at=log.created_at,
        )
        for log in logs
    ]
