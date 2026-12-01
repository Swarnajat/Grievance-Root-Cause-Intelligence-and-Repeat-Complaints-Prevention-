"""CSV data import, PII redaction workflow, and model governance endpoints."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.models.domain import DataImportJob, ModelVersion, User
from app.schemas.api import DataImportJobResponse, ModelVersionResponse
from app.services.import_service import process_csv_import


router = APIRouter(tags=["Data Management & Model Governance"])


@router.post("/data/import", response_model=DataImportJobResponse)
async def upload_grievance_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("data:import")),
    db: Session = Depends(get_db),
) -> DataImportJobResponse:
    raw_bytes = await file.read()
    try:
        job = process_csv_import(
            db,
            filename=file.filename or "upload.csv",
            raw_bytes=raw_bytes,
            actor=current_user,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    return DataImportJobResponse(
        id=job.id,
        filename=job.filename,
        file_size_bytes=job.file_size_bytes,
        total_rows=job.total_rows,
        valid_rows=job.valid_rows,
        rejected_rows=job.rejected_rows,
        duplicate_rows=job.duplicate_rows,
        pii_fields_redacted=job.pii_fields_redacted,
        status=job.status,
        quality_report_json=job.quality_report_json,
        created_at=job.created_at,
    )


@router.get("/data/imports", response_model=List[DataImportJobResponse])
def list_import_jobs(
    _current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> List[DataImportJobResponse]:
    jobs = db.scalars(
        select(DataImportJob).order_by(DataImportJob.created_at.desc()).limit(25)
    ).all()
    return [
        DataImportJobResponse(
            id=j.id,
            filename=j.filename,
            file_size_bytes=j.file_size_bytes,
            total_rows=j.total_rows,
            valid_rows=j.valid_rows,
            rejected_rows=j.rejected_rows,
            duplicate_rows=j.duplicate_rows,
            pii_fields_redacted=j.pii_fields_redacted,
            status=j.status,
            quality_report_json=j.quality_report_json,
            created_at=j.created_at,
        )
        for j in jobs
    ]


@router.get("/models/versions", response_model=List[ModelVersionResponse])
def list_model_versions(
    _current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> List[ModelVersionResponse]:
    versions = db.scalars(
        select(ModelVersion).order_by(ModelVersion.evaluated_at.desc())
    ).all()
    return [
        ModelVersionResponse(
            id=v.id,
            version_tag=v.version_tag,
            provider_name=v.provider_name,
            embedding_method=v.embedding_method,
            clustering_method=v.clustering_method,
            classification_f1=v.classification_f1,
            duplicate_precision=v.duplicate_precision,
            cluster_silhouette=v.cluster_silhouette,
            root_cause_acceptance_rate=v.root_cause_acceptance_rate,
            notes=v.notes,
            is_active=v.is_active,
            evaluated_at=v.evaluated_at,
        )
        for v in versions
    ]
