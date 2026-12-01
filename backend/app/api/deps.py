"""FastAPI dependencies for authentication, RBAC permissions, CSRF, and rate limits."""

from __future__ import annotations

from typing import Callable

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_access_token, rate_limiter, verify_csrf_tokens
from app.models.domain import User
from app.services.auth_service import get_user_permissions


bearer_scheme = HTTPBearer(auto_error=False)


def enforce_rate_limit(request: Request) -> None:
    """Apply sliding-window rate limiting per client IP."""
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(f"api:{client_ip}", settings.RATE_LIMIT_PER_MINUTE):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please retry shortly.",
        )


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT token and load active user with role & scope relations."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials missing.",
        )
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
        )

    user = db.scalar(
        select(User)
        .options(
            joinedload(User.role),
            joinedload(User.department),
            joinedload(User.district),
        )
        .where(User.id == user_id)
    )
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or does not exist.",
        )

    # Enforce double-submit CSRF validation on state-changing requests when cookie is set
    settings = get_settings()
    if settings.CSRF_ENABLED and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        csrf_cookie = request.cookies.get("jd_csrf")
        csrf_header = request.headers.get("X-CSRF-Token")
        if csrf_cookie and not verify_csrf_tokens(csrf_cookie, csrf_header):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token validation failed.",
            )

    return user


def require_permission(permission_code: str) -> Callable[[User, Session], User]:
    """Return a dependency enforcing that the authenticated user holds `permission_code`."""

    def _checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        perms = get_user_permissions(db, current_user)
        if permission_code not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission_code}",
            )
        return current_user

    return _checker
