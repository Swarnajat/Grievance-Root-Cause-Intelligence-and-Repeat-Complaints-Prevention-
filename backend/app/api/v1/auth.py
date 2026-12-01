"""Authentication and reference metadata endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, generate_csrf_token, rate_limiter
from app.models.domain import Department, District, GrievanceCategory, User
from app.schemas.api import (
    LoginRequest,
    LoginResponse,
    ReferenceCategory,
    ReferenceDataResponse,
    ReferenceDepartment,
    ReferenceDistrict,
    UserProfile,
)
from app.services.auth_service import authenticate_user, build_user_profile
from app.services.governance_service import record_audit_event


router = APIRouter(tags=["Authentication & Reference"])


@router.post("/auth/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> LoginResponse:
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(f"login:{client_ip}", settings.LOGIN_RATE_LIMIT_PER_MINUTE):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please wait a minute.",
        )

    user = authenticate_user(db, payload.username, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    token = create_access_token(
        subject=user.id,
        role=user.role.name.value,
        department_id=user.department_id,
        district_id=user.district_id,
    )
    csrf_token = generate_csrf_token()
    response.set_cookie(
        key="jd_csrf",
        value=csrf_token,
        httponly=False,
        samesite="lax",
        secure=settings.APP_ENV == "production",
    )

    record_audit_event(
        db,
        actor=user,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=user.id,
        details={"role": user.role.name.value},
    )
    db.commit()

    return LoginResponse(
        access_token=token,
        csrf_token=csrf_token,
        user=build_user_profile(db, user),
        demo_mode=settings.DEMO_MODE,
    )


@router.get("/auth/me", response_model=UserProfile)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfile:
    return build_user_profile(db, current_user)


@router.get("/reference-data", response_model=ReferenceDataResponse)
def get_reference_data(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReferenceDataResponse:
    settings = get_settings()
    depts = db.scalars(select(Department).order_by(Department.name_en)).all()
    dists = db.scalars(select(District).order_by(District.name_en)).all()
    cats = db.scalars(select(GrievanceCategory).order_by(GrievanceCategory.category_name)).all()

    return ReferenceDataResponse(
        departments=[
            ReferenceDepartment(
                id=d.id, code=d.code, name_en=d.name_en, name_hi=d.name_hi
            )
            for d in depts
        ],
        districts=[
            ReferenceDistrict(
                id=d.id,
                code=d.code,
                name_en=d.name_en,
                name_hi=d.name_hi,
                division=d.division,
                centroid_lat=d.centroid_lat,
                centroid_lng=d.centroid_lng,
            )
            for d in dists
        ],
        categories=[
            ReferenceCategory(
                id=c.id,
                department_id=c.department_id,
                category_name=c.category_name,
                subcategory_name=c.subcategory_name,
                service_standard_days=c.service_standard_days,
            )
            for c in cats
        ],
        demo_mode=settings.DEMO_MODE,
    )
