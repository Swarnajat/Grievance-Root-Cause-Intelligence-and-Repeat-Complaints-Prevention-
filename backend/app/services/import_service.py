"""Secure CSV ingestion, schema validation, PII redaction, and incremental analytics."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.nlp_engine import MultilingualNLPEngine
from app.ai.pii_redactor import PIIRedactor
from app.core.config import get_settings
from app.core.security import hash_citizen_identifier
from app.models.domain import (
    DataImportJob,
    Department,
    District,
    Grievance,
    GrievanceCategory,
    GrievanceCluster,
    GrievanceStatus,
    RepeatType,
    User,
)
from app.services.analytics_service import dashboard_cache
from app.services.governance_service import record_audit_event


REQUIRED_COLUMNS = {"grievance_id", "grievance_description", "department", "district"}
OPTIONAL_COLUMNS = {
    "category",
    "subcategory",
    "block",
    "village_or_ward",
    "scheme_code",
    "registration_timestamp",
    "resolution_timestamp",
    "status",
    "reopen_indicator",
    "repeat_indicator",
    "service_category",
    "resolution_remarks",
}


def neutralize_csv_formula(value: str) -> str:
    """Prevent CSV formula injection on export or re-display."""
    cleaned = (value or "").strip()
    if cleaned and cleaned[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{cleaned}"
    return cleaned


def _parse_bool(val: str | None) -> bool:
    return (val or "").strip().lower() in {"1", "true", "yes", "y"}


def _parse_dt(val: str | None) -> datetime | None:
    if not val or not val.strip():
        return None
    raw = val.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(raw)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _parse_status(val: str | None, is_reopened: bool) -> GrievanceStatus:
    if is_reopened:
        return GrievanceStatus.REOPENED
    norm = (val or "").strip().lower()
    mapping = {
        "open": GrievanceStatus.OPEN,
        "in_progress": GrievanceStatus.IN_PROGRESS,
        "resolved": GrievanceStatus.RESOLVED,
        "reopened": GrievanceStatus.REOPENED,
        "closed": GrievanceStatus.CLOSED,
    }
    return mapping.get(norm, GrievanceStatus.OPEN)


def process_csv_import(
    db: Session,
    *,
    filename: str,
    raw_bytes: bytes,
    actor: User,
) -> DataImportJob:
    """Validate uploaded CSV, redact PII, detect near-duplicates, and store valid records."""
    settings = get_settings()
    if not filename.lower().endswith(".csv"):
        raise ValueError("Only .csv files are permitted.")
    if len(raw_bytes) == 0:
        raise ValueError("Uploaded file is empty.")
    if len(raw_bytes) > settings.MAX_UPLOAD_BYTES:
        raise ValueError(
            f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
        )

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("File must be valid UTF-8 encoded CSV text.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV file has no header row.")

    headers = {h.strip().lower() for h in reader.fieldnames if h}
    missing_req = REQUIRED_COLUMNS - headers
    if missing_req:
        raise ValueError(
            f"Missing required CSV columns: {', '.join(sorted(missing_req))}"
        )

    depts = {d.code.lower(): d for d in db.scalars(select(Department)).all()}
    for d in list(depts.values()):
        depts[d.name_en.lower()] = d

    dists = {d.code.lower(): d for d in db.scalars(select(District)).all()}
    for d in list(dists.values()):
        dists[d.name_en.lower()] = d

    categories = list(db.scalars(select(GrievanceCategory)).all())
    existing_codes = set(db.scalars(select(Grievance.complaint_code)).all())
    existing_texts = list(
        db.execute(
            select(Grievance.id, Grievance.redacted_description).limit(250)
        ).all()
    )

    redactor = PIIRedactor()
    nlp = MultilingualNLPEngine(settings.AI_MODEL_VERSION)

    total_rows = 0
    valid_rows = 0
    rejected_rows = 0
    duplicate_rows = 0
    pii_redacted_total = 0
    missing_field_counts: Dict[str, int] = {col: 0 for col in OPTIONAL_COLUMNS}
    rejection_reasons: List[str] = []
    ingested_texts: List[Tuple[str, str]] = []

    for row_idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw_row.items()}

        g_code = neutralize_csv_formula(row.get("grievance_id", ""))
        raw_desc = neutralize_csv_formula(row.get("grievance_description", ""))
        dept_key = row.get("department", "").lower()
        dist_key = row.get("district", "").lower()

        if not g_code or len(raw_desc) < 8:
            rejected_rows += 1
            rejection_reasons.append(f"Row {row_idx}: missing grievance_id or short description.")
            continue
        if g_code in existing_codes:
            duplicate_rows += 1
            continue

        dept = depts.get(dept_key)
        dist = dists.get(dist_key)
        if not dept or not dist:
            rejected_rows += 1
            rejection_reasons.append(
                f"Row {row_idx}: unrecognised department '{row.get('department')}' or district '{row.get('district')}'."
            )
            continue

        for opt in OPTIONAL_COLUMNS:
            if not row.get(opt):
                missing_field_counts[opt] += 1

        desc_red = redactor.redact(raw_desc)
        rem_red = redactor.redact(neutralize_csv_formula(row.get("resolution_remarks", "")))
        pii_redacted_total += desc_red.redacted_count + rem_red.redacted_count

        lang = nlp.detect_language(desc_red.redacted_text)
        dept_cats = [
            (c.id, c.category_name, c.keywords_en, c.keywords_hi)
            for c in categories
            if c.department_id == dept.id
        ]
        if not dept_cats:
            dept_cats = [(categories[0].id, categories[0].category_name, [], [])]
        cat_id, _cat_name, _hits = nlp.classify_category(desc_red.redacted_text, dept_cats)

        is_reopened = _parse_bool(row.get("reopen_indicator"))
        is_repeat = _parse_bool(row.get("repeat_indicator")) or is_reopened
        status = _parse_status(row.get("status"), is_reopened)

        reg_at = _parse_dt(row.get("registration_timestamp")) or datetime.now(timezone.utc)
        res_at = _parse_dt(row.get("resolution_timestamp"))

        # Check near-duplication against recent + batch records
        near_dup_id = None
        sim_score = 0.0
        probe_pool = [*existing_texts[-80:], *ingested_texts[-40:]]
        if probe_pool:
            matches = nlp.find_near_duplicates(
                [desc_red.redacted_text, *[t for _, t in probe_pool]],
                threshold=0.80,
            )
            for m in matches:
                if m.source_index == 0:
                    near_dup_id = probe_pool[m.target_index - 1][0]
                    sim_score = m.similarity
                    break

        if near_dup_id is not None:
            r_type = RepeatType.DUPLICATE_SUBMISSION
            duplicate_rows += 1
            is_repeat = True
        elif is_reopened:
            r_type = RepeatType.REOPENED_GRIEVANCE
        elif is_repeat:
            r_type = RepeatType.LEGITIMATE_REPEAT
        else:
            r_type = RepeatType.FIRST_TIME

        # Link to matching district+department cluster if available
        cluster = db.scalar(
            select(GrievanceCluster)
            .where(
                GrievanceCluster.department_id == dept.id,
                GrievanceCluster.district_id == dist.id,
            )
            .limit(1)
        )

        grievance = Grievance(
            complaint_code=g_code,
            department_id=dept.id,
            district_id=dist.id,
            category_id=cat_id,
            block_name=row.get("block") or f"{dist.name_en} Central",
            village_or_ward=row.get("village_or_ward") or "Aggregated Locality",
            scheme_code=row.get("scheme_code") or None,
            service_type=row.get("service_category") or "General Public Service",
            language=lang,
            redacted_description=desc_red.redacted_text,
            redacted_remarks=rem_red.redacted_text or None,
            pii_redacted_count=desc_red.redacted_count + rem_red.redacted_count,
            status=status,
            is_repeat=is_repeat,
            is_reopened=is_reopened,
            repeat_type=r_type,
            citizen_hash=hash_citizen_identifier(f"csv-{g_code}"),
            near_duplicate_of_id=near_dup_id,
            similarity_score=sim_score,
            cluster_id=cluster.id if cluster else None,
            registered_at=reg_at,
            resolved_at=res_at,
            is_demo_data=True,
        )
        db.add(grievance)
        db.flush()
        if cluster:
            cluster.grievance_count += 1
            if is_repeat:
                cluster.repeat_count += 1

        existing_codes.add(g_code)
        ingested_texts.append((grievance.id, grievance.redacted_description))
        valid_rows += 1

    quality_report: Dict[str, Any] = {
        "schema_validated": True,
        "required_columns_present": sorted(REQUIRED_COLUMNS),
        "missing_optional_field_counts": missing_field_counts,
        "sample_rejection_reasons": rejection_reasons[:10],
        "pii_guardrail": "Aadhaar, phone numbers, emails, names, and house numbers scrubbed prior to storage.",
    }

    job = DataImportJob(
        uploaded_by_id=actor.id,
        filename=filename[:180],
        file_size_bytes=len(raw_bytes),
        total_rows=total_rows,
        valid_rows=valid_rows,
        rejected_rows=rejected_rows,
        duplicate_rows=duplicate_rows,
        pii_fields_redacted=pii_redacted_total,
        status="completed" if valid_rows > 0 or rejected_rows == 0 else "completed_with_errors",
        quality_report_json=quality_report,
    )
    db.add(job)
    record_audit_event(
        db,
        actor=actor,
        action="CSV_DATA_IMPORTED",
        entity_type="data_import_job",
        entity_id=filename[:80],
        details={
            "total_rows": total_rows,
            "valid_rows": valid_rows,
            "rejected_rows": rejected_rows,
            "pii_fields_redacted": pii_redacted_total,
        },
    )
    db.commit()
    db.refresh(job)
    dashboard_cache.invalidate_all()
    return job
