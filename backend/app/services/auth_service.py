"""Authentication, RBAC permissions, and department/district data scoping."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import verify_password
from app.models.domain import (
    Permission,
    Role,
    RoleName,
    RolePermission,
    User,
)
from app.schemas.api import UserProfile


ROLE_PERMISSIONS_MAP: Dict[RoleName, List[str]] = {
    RoleName.STATE_ADMIN: [
        "dashboard:read",
        "grievances:read",
        "clusters:read",
        "root_cause:read",
        "root_cause:review",
        "interventions:read",
        "interventions:write",
        "analytics:read",
        "data:import",
        "audit:read",
        "reports:export",
    ],
    RoleName.DEPARTMENT_OFFICER: [
        "dashboard:read",
        "grievances:read",
        "clusters:read",
        "root_cause:read",
        "root_cause:review",
        "interventions:read",
        "interventions:write",
        "analytics:read",
        "reports:export",
    ],
    RoleName.DISTRICT_OFFICER: [
        "dashboard:read",
        "grievances:read",
        "clusters:read",
        "root_cause:read",
        "root_cause:review",
        "interventions:read",
        "interventions:write",
        "analytics:read",
        "reports:export",
    ],
    RoleName.DATA_ANALYST: [
        "dashboard:read",
        "grievances:read",
        "clusters:read",
        "root_cause:read",
        "interventions:read",
        "analytics:read",
        "data:import",
        "reports:export",
    ],
    RoleName.AUDITOR: [
        "dashboard:read",
        "grievances:read",
        "clusters:read",
        "root_cause:read",
        "interventions:read",
        "analytics:read",
        "audit:read",
        "reports:export",
    ],
}


def get_user_permissions(db: Session, user: User) -> List[str]:
    """Resolve permission codes assigned to the user's role."""
    stmt = (
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == user.role_id)
    )
    codes = list(db.scalars(stmt).all())
    if codes:
        return sorted(codes)
    return sorted(ROLE_PERMISSIONS_MAP.get(user.role.name, []))


def build_user_profile(db: Session, user: User) -> UserProfile:
    """Construct a safe user profile DTO without password hashes."""
    return UserProfile(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        role=user.role.name,
        role_display_name=user.role.display_name,
        department_id=user.department_id,
        department_name=user.department.name_en if user.department else None,
        district_id=user.district_id,
        district_name=user.district.name_en if user.district else None,
        permissions=get_user_permissions(db, user),
    )


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """Authenticate active user with constant-time bcrypt verification."""
    stmt = (
        select(User)
        .options(
            joinedload(User.role),
            joinedload(User.department),
            joinedload(User.district),
        )
        .where(User.username == username.strip().lower())
    )
    user = db.scalar(stmt)
    if not user or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def resolve_scope_filters(
    user: User,
    requested_department_id: Optional[str] = None,
    requested_district_id: Optional[str] = None,
) -> Tuple[Optional[str], Optional[str]]:
    """Enforce server-side department/district isolation based on user role."""
    role_name = user.role.name
    effective_dept = requested_department_id
    effective_dist = requested_district_id

    if role_name == RoleName.DEPARTMENT_OFFICER and user.department_id:
        effective_dept = user.department_id
    if role_name == RoleName.DISTRICT_OFFICER and user.district_id:
        effective_dist = user.district_id

    return effective_dept, effective_dist


def enforce_entity_scope(
    user: User,
    entity_department_id: Optional[str],
    entity_district_id: Optional[str],
) -> bool:
    """Return True iff the user is authorised to access/mutate the entity."""
    role_name = user.role.name
    if role_name == RoleName.DEPARTMENT_OFFICER and user.department_id:
        if entity_department_id != user.department_id:
            return False
    if role_name == RoleName.DISTRICT_OFFICER and user.district_id:
        if entity_district_id != user.district_id:
            return False
    return True
