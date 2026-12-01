"""Aggregated analytical queries, repeat intelligence, geographic hotspots, and impact metrics."""

from __future__ import annotations

import time
from collections import defaultdict
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.domain import (
    Department,
    District,
    Grievance,
    GrievanceCategory,
    GrievanceCluster,
    Intervention,
    InterventionStatus,
    RepeatType,
    RootCauseHypothesis,
    VerificationStatus,
)
from app.schemas.api import (
    DashboardOverviewResponse,
    DepartmentDistributionItem,
    DistrictConcentrationItem,
    DistrictGeoFeature,
    EmergingAlertItem,
    GeographicHotspotsResponse,
    ImpactRecord,
    ImpactTrackerResponse,
    InterventionPerformanceSummary,
    KpiMetric,
    RecurringProblemItem,
    RepeatAnalyticsResponse,
    RepeatBreakdownItem,
    RepeatHotspotItem,
    TrendPoint,
)


class SimpleTTLCache:
    """Thread-safe TTL cache for expensive dashboard aggregations."""

    def __init__(self, ttl_seconds: int = 30) -> None:
        self._ttl = ttl_seconds
        self._store: Dict[str, Tuple[float, Any]] = {}
        self._lock = Lock()

    def get(self, key: str) -> Optional[Any]:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            ts, value = entry
            if now - ts > self._ttl:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._store[key] = (time.monotonic(), value)

    def invalidate_all(self) -> None:
        with self._lock:
            self._store.clear()


dashboard_cache = SimpleTTLCache(ttl_seconds=20)


def _apply_grievance_filters(
    stmt,
    department_id: Optional[str],
    district_id: Optional[str],
    date_from: Optional[datetime],
    date_to: Optional[datetime],
):
    stmt = stmt.where(Grievance.is_deleted.is_(False))
    if department_id:
        stmt = stmt.where(Grievance.department_id == department_id)
    if district_id:
        stmt = stmt.where(Grievance.district_id == district_id)
    if date_from:
        stmt = stmt.where(Grievance.registered_at >= date_from)
    if date_to:
        stmt = stmt.where(Grievance.registered_at <= date_to)
    return stmt


def get_dashboard_overview(
    db: Session,
    *,
    department_id: Optional[str] = None,
    district_id: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
) -> DashboardOverviewResponse:
    """Compute executive KPIs with explicit definitions and aggregated charts."""
    cache_key = f"overview:{department_id}:{district_id}:{date_from}:{date_to}"
    cached = dashboard_cache.get(cache_key)
    if cached is not None:
        return cached

    # 1. Core grievance counts
    base_counts = db.execute(
        _apply_grievance_filters(
            select(
                func.count(Grievance.id),
                func.sum(case((Grievance.is_repeat.is_(True), 1), else_=0)),
                func.sum(
                    case(
                        (Grievance.repeat_type == RepeatType.DUPLICATE_SUBMISSION, 1),
                        else_=0,
                    )
                ),
            ),
            department_id,
            district_id,
            date_from,
            date_to,
        )
    ).one()

    total_grievances = int(base_counts[0] or 0)
    repeat_grievances = int(base_counts[1] or 0)
    repeat_rate = round((repeat_grievances / total_grievances) * 100, 1) if total_grievances else 0.0

    # 2. Clusters & Hypotheses
    cluster_stmt = select(GrievanceCluster)
    if department_id:
        cluster_stmt = cluster_stmt.where(GrievanceCluster.department_id == department_id)
    if district_id:
        cluster_stmt = cluster_stmt.where(GrievanceCluster.district_id == district_id)
    clusters = list(
        db.scalars(
            cluster_stmt.options(
                joinedload(GrievanceCluster.department),
                joinedload(GrievanceCluster.district),
            )
        ).all()
    )
    cluster_ids = [c.id for c in clusters]

    hyp_stmt = select(RootCauseHypothesis)
    if cluster_ids:
        hyp_stmt = hyp_stmt.where(RootCauseHypothesis.cluster_id.in_(cluster_ids))
    else:
        hyp_stmt = hyp_stmt.where(RootCauseHypothesis.id == "__none__")
    hypotheses = list(db.scalars(hyp_stmt).all())

    awaiting_verification = sum(
        1
        for h in hypotheses
        if h.verification_status
        in (VerificationStatus.AI_GENERATED, VerificationStatus.PENDING_VERIFICATION)
    )
    emerging_alerts_clusters = [c for c in clusters if c.is_emerging_alert]

    # 3. Interventions
    intv_stmt = select(Intervention)
    if department_id:
        intv_stmt = intv_stmt.where(Intervention.department_id == department_id)
    if district_id:
        intv_stmt = intv_stmt.where(Intervention.district_id == district_id)
    interventions = list(db.scalars(intv_stmt).all())

    initiated_cnt = sum(
        1
        for iv in interventions
        if iv.status
        in (
            InterventionStatus.ACCEPTED,
            InterventionStatus.IN_PROGRESS,
            InterventionStatus.COMPLETED,
        )
    )
    in_progress_cnt = sum(
        1 for iv in interventions if iv.status == InterventionStatus.IN_PROGRESS
    )
    completed_cnt = sum(
        1 for iv in interventions if iv.status == InterventionStatus.COMPLETED
    )
    completion_rate = (
        round((completed_cnt / initiated_cnt) * 100, 1) if initiated_cnt else 0.0
    )

    measured_changes: List[float] = []
    for iv in interventions:
        if iv.baseline_repeat_count > 0 and iv.post_repeat_count is not None:
            pct = ((iv.post_repeat_count - iv.baseline_repeat_count) / iv.baseline_repeat_count) * 100
            measured_changes.append(pct)
    avg_repeat_change = (
        round(sum(measured_changes) / len(measured_changes), 1)
        if measured_changes
        else 0.0
    )

    # 4. Trends by ISO week
    grievance_rows = db.execute(
        _apply_grievance_filters(
            select(
                Grievance.registered_at,
                Grievance.is_repeat,
                Grievance.repeat_type,
            ),
            department_id,
            district_id,
            date_from,
            date_to,
        )
    ).all()

    weekly_buckets: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"total": 0, "repeat": 0, "dup": 0}
    )
    for reg_at, is_rep, r_type in grievance_rows:
        iso_year, iso_week, _ = reg_at.isocalendar()
        key = f"{iso_year}-W{iso_week:02d}"
        weekly_buckets[key]["total"] += 1
        if is_rep:
            weekly_buckets[key]["repeat"] += 1
        if r_type == RepeatType.DUPLICATE_SUBMISSION:
            weekly_buckets[key]["dup"] += 1

    trends: List[TrendPoint] = []
    for period in sorted(weekly_buckets.keys()):
        b = weekly_buckets[period]
        rate = round((b["repeat"] / b["total"]) * 100, 1) if b["total"] else 0.0
        trends.append(
            TrendPoint(
                period=period,
                total_grievances=b["total"],
                repeat_grievances=b["repeat"],
                duplicate_grievances=b["dup"],
                repeat_rate_pct=rate,
            )
        )

    # 5. Department Distribution
    dept_rows = db.execute(
        _apply_grievance_filters(
            select(
                Department.id,
                Department.code,
                Department.name_en,
                func.count(Grievance.id),
                func.sum(case((Grievance.is_repeat.is_(True), 1), else_=0)),
            )
            .join(Department, Department.id == Grievance.department_id)
            .group_by(Department.id, Department.code, Department.name_en),
            department_id,
            district_id,
            date_from,
            date_to,
        )
    ).all()
    dept_dist = [
        DepartmentDistributionItem(
            department_id=d_id,
            department_code=d_code,
            department_name=d_name,
            total_count=int(tot),
            repeat_count=int(rep or 0),
            repeat_rate_pct=round(((rep or 0) / tot) * 100, 1) if tot else 0.0,
        )
        for d_id, d_code, d_name, tot, rep in sorted(
            dept_rows, key=lambda r: r[3], reverse=True
        )
    ]

    # 6. District Concentration
    cluster_by_dist: Dict[str, int] = defaultdict(int)
    for c in clusters:
        cluster_by_dist[c.district_id] += 1

    dist_rows = db.execute(
        _apply_grievance_filters(
            select(
                District.id,
                District.name_en,
                District.division,
                func.count(Grievance.id),
                func.sum(case((Grievance.is_repeat.is_(True), 1), else_=0)),
            )
            .join(District, District.id == Grievance.district_id)
            .group_by(District.id, District.name_en, District.division),
            department_id,
            district_id,
            date_from,
            date_to,
        )
    ).all()
    dist_conc = [
        DistrictConcentrationItem(
            district_id=dist_id,
            district_name=dist_name,
            division=division,
            total_count=int(tot),
            repeat_count=int(rep or 0),
            repeat_rate_pct=round(((rep or 0) / tot) * 100, 1) if tot else 0.0,
            open_clusters=cluster_by_dist.get(dist_id, 0),
        )
        for dist_id, dist_name, division, tot, rep in sorted(
            dist_rows, key=lambda r: r[3], reverse=True
        )
    ]

    top_problems = [
        RecurringProblemItem(
            cluster_id=c.id,
            cluster_code=c.cluster_code,
            title_en=c.title_en,
            title_hi=c.title_hi,
            department_name=c.department.name_en,
            district_name=c.district.name_en,
            grievance_count=c.grievance_count,
            repeat_count=c.repeat_count,
            cohesion_score=c.cohesion_score,
            is_emerging_alert=c.is_emerging_alert,
        )
        for c in sorted(clusters, key=lambda x: x.grievance_count, reverse=True)[:6]
    ]

    alerts = [
        EmergingAlertItem(
            cluster_id=c.id,
            cluster_code=c.cluster_code,
            title_en=c.title_en,
            department_name=c.department.name_en,
            district_name=c.district.name_en,
            grievance_count=c.grievance_count,
            time_window_days=c.time_window_days,
            reason=f"{c.repeat_count} repeat/linked reports across {c.unique_locality_count} localities within {c.time_window_days} days.",
        )
        for c in emerging_alerts_clusters[:5]
    ]

    kpis = [
        KpiMetric(
            key="total_grievances",
            label="Total Grievances Analysed",
            value=total_grievances,
            unit="records",
            definition="Count of PII-redacted grievance records within active scope and date filters.",
            calculation_method="COUNT(grievances.id) WHERE is_deleted = false AND scope filters match.",
        ),
        KpiMetric(
            key="repeat_rate",
            label="Repeat Complaint Rate",
            value=repeat_rate,
            unit="%",
            definition="Share of analysed grievances flagged as duplicate, reopened, legitimate repeat, or multi-citizen cluster recurrence.",
            calculation_method="(COUNT(is_repeat = true) / Total Grievances) * 100.",
        ),
        KpiMetric(
            key="root_cause_clusters",
            label="Potential Root-Cause Clusters",
            value=len(clusters),
            unit="clusters",
            definition="Spatio-temporal and semantic complaint clusters grouped for systemic investigation.",
            calculation_method="COUNT(grievance_clusters.id) matching active department/district scope.",
        ),
        KpiMetric(
            key="awaiting_verification",
            label="Awaiting Departmental Verification",
            value=awaiting_verification,
            unit="hypotheses",
            definition="AI-generated root-cause hypotheses not yet verified or rejected by an authorised officer.",
            calculation_method="COUNT(root_cause_hypotheses) WHERE status IN ('ai_generated', 'pending_verification').",
        ),
        KpiMetric(
            key="emerging_alerts",
            label="Emerging Issue Alerts",
            value=len(emerging_alerts_clusters),
            unit="alerts",
            definition="Clusters showing rapid multi-locality concentration spikes requiring priority inspection.",
            calculation_method="COUNT(grievance_clusters) WHERE is_emerging_alert = true.",
        ),
        KpiMetric(
            key="interventions_initiated",
            label="Preventive Interventions Initiated",
            value=initiated_cnt,
            unit="actions",
            definition="Preventive recommendations accepted, in progress, or completed by departments.",
            calculation_method="COUNT(interventions) WHERE status IN ('accepted', 'in_progress', 'completed').",
        ),
        KpiMetric(
            key="intervention_completion_rate",
            label="Intervention Completion Rate",
            value=completion_rate,
            unit="%",
            definition="Percentage of initiated preventive actions marked completed with verification evidence.",
            calculation_method="(Completed Interventions / Initiated Interventions) * 100.",
        ),
        KpiMetric(
            key="repeat_change_pct",
            label="Change in Repeat Complaint Rate",
            value=avg_repeat_change,
            unit="%",
            definition="Mean observed percentage change in repeat complaints across interventions with post-monitoring data (correlation, not sole causation).",
            calculation_method="AVG((post_repeat_count - baseline_repeat_count) / baseline_repeat_count * 100).",
        ),
    ]

    result = DashboardOverviewResponse(
        provenance_notice="DEMONSTRATION DATA: All records and metrics below are synthetic Madhya Pradesh demonstration figures for analytical evaluation, not official state statistics.",
        is_demo_data=True,
        kpis=kpis,
        trends=trends,
        department_distribution=dept_dist,
        district_concentration=dist_conc,
        top_recurring_problems=top_problems,
        emerging_alerts=alerts,
        intervention_performance=InterventionPerformanceSummary(
            initiated=initiated_cnt,
            in_progress=in_progress_cnt,
            completed=completed_cnt,
            completion_rate_pct=completion_rate,
            avg_repeat_change_pct=avg_repeat_change,
        ),
    )
    dashboard_cache.set(cache_key, result)
    return result


def get_repeat_analytics(
    db: Session,
    *,
    department_id: Optional[str] = None,
    district_id: Optional[str] = None,
) -> RepeatAnalyticsResponse:
    """Compute repeat complaint breakdowns distinguishing duplicates, reopenings, and systemic clusters."""
    rows = db.execute(
        _apply_grievance_filters(
            select(
                Grievance.repeat_type,
                Grievance.registered_at,
                Grievance.is_reopened,
                Grievance.scheme_code,
                Grievance.block_name,
                District.name_en,
                Department.name_en,
            )
            .join(District, District.id == Grievance.district_id)
            .join(Department, Department.id == Grievance.department_id),
            department_id,
            district_id,
            None,
            None,
        )
    ).all()

    total = len(rows)
    counts_by_type: Dict[RepeatType, int] = defaultdict(int)
    weekly: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"total": 0, "repeat": 0, "dup": 0}
    )
    hotspot_agg: Dict[Tuple[str, str, str, Optional[str]], Dict[str, int]] = defaultdict(
        lambda: {"total": 0, "repeat": 0, "reopen": 0, "dup": 0}
    )
    post_disposal_recurrence = 0

    for r_type, reg_at, is_reop, scheme, block, dist_name, dept_name in rows:
        counts_by_type[r_type] += 1
        if is_reop or r_type == RepeatType.REOPENED_GRIEVANCE:
            post_disposal_recurrence += 1

        iso_year, iso_week, _ = reg_at.isocalendar()
        wkey = f"{iso_year}-W{iso_week:02d}"
        weekly[wkey]["total"] += 1
        if r_type != RepeatType.FIRST_TIME:
            weekly[wkey]["repeat"] += 1
        if r_type == RepeatType.DUPLICATE_SUBMISSION:
            weekly[wkey]["dup"] += 1

        hkey = (dist_name, dept_name, block, scheme)
        hotspot_agg[hkey]["total"] += 1
        if r_type != RepeatType.FIRST_TIME:
            hotspot_agg[hkey]["repeat"] += 1
        if is_reop:
            hotspot_agg[hkey]["reopen"] += 1
        if r_type == RepeatType.DUPLICATE_SUBMISSION:
            hotspot_agg[hkey]["dup"] += 1

    meta = {
        RepeatType.FIRST_TIME: ("First-Time Grievance", "Unique initial grievance with no detected near-duplicate or repeat link."),
        RepeatType.DUPLICATE_SUBMISSION: ("Duplicate Submission", "Near-duplicate text/citizen hash within a short window; should not inflate root-cause volume."),
        RepeatType.LEGITIMATE_REPEAT: ("Legitimate Repeat Complaint", "Same citizen reporting unresolved recurring service disruption over time."),
        RepeatType.REOPENED_GRIEVANCE: ("Reopened After Disposal", "Ticket marked resolved/closed but reopened due to persisting ground failure."),
        RepeatType.MULTI_CITIZEN_CLUSTER: ("Multi-Citizen Systemic Cluster", "Different citizens in the same locality/scheme reporting the same underlying failure."),
    }

    breakdown = [
        RepeatBreakdownItem(
            repeat_type=rt,
            label=meta[rt][0],
            description=meta[rt][1],
            count=counts_by_type[rt],
            share_pct=round((counts_by_type[rt] / total) * 100, 1) if total else 0.0,
        )
        for rt in RepeatType
    ]

    trends = [
        TrendPoint(
            period=p,
            total_grievances=v["total"],
            repeat_grievances=v["repeat"],
            duplicate_grievances=v["dup"],
            repeat_rate_pct=round((v["repeat"] / v["total"]) * 100, 1) if v["total"] else 0.0,
        )
        for p, v in sorted(weekly.items())
    ]

    hotspots = [
        RepeatHotspotItem(
            district_name=k[0],
            department_name=k[1],
            block_name=k[2],
            scheme_code=k[3],
            total_count=v["total"],
            repeat_count=v["repeat"],
            reopened_count=v["reopen"],
            duplicate_count=v["dup"],
            repeat_rate_pct=round((v["repeat"] / v["total"]) * 100, 1) if v["total"] else 0.0,
        )
        for k, v in sorted(
            hotspot_agg.items(), key=lambda kv: kv[1]["repeat"], reverse=True
        )[:12]
    ]

    post_intv_sum = db.scalar(
        select(func.sum(Intervention.post_repeat_count)).where(
            Intervention.post_repeat_count.is_not(None)
        )
    )

    return RepeatAnalyticsResponse(
        is_demo_data=True,
        caveat_notice="Similar complaint text does not automatically mean the same citizen or the same root cause. Duplicates are separated from multi-citizen systemic clusters.",
        breakdown=breakdown,
        trends=trends,
        hotspots=hotspots,
        post_disposal_recurrence_count=post_disposal_recurrence,
        post_intervention_recurrence_count=int(post_intv_sum or 0),
    )


def get_geographic_hotspots(
    db: Session,
    *,
    department_id: Optional[str] = None,
    district_id: Optional[str] = None,
    category_id: Optional[str] = None,
) -> GeographicHotspotsResponse:
    """Return district-level and block-aggregated hotspots without exposing individual locations."""
    dist_stmt = select(District)
    if district_id:
        dist_stmt = dist_stmt.where(District.id == district_id)
    districts = list(db.scalars(dist_stmt).all())

    g_stmt = (
        select(
            Grievance.district_id,
            Grievance.block_name,
            Grievance.is_repeat,
            GrievanceCategory.category_name,
        )
        .join(GrievanceCategory, GrievanceCategory.id == Grievance.category_id)
        .where(Grievance.is_deleted.is_(False))
    )
    if department_id:
        g_stmt = g_stmt.where(Grievance.department_id == department_id)
    if district_id:
        g_stmt = g_stmt.where(Grievance.district_id == district_id)
    if category_id:
        g_stmt = g_stmt.where(Grievance.category_id == category_id)

    rows = db.execute(g_stmt).all()

    by_dist_total: Dict[str, int] = defaultdict(int)
    by_dist_rep: Dict[str, int] = defaultdict(int)
    by_dist_cats: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    by_dist_blocks: Dict[str, Dict[str, Dict[str, int]]] = defaultdict(
        lambda: defaultdict(lambda: {"total": 0, "repeat": 0})
    )

    for d_id, block, is_rep, cat_name in rows:
        by_dist_total[d_id] += 1
        if is_rep:
            by_dist_rep[d_id] += 1
        by_dist_cats[d_id][cat_name] += 1
        by_dist_blocks[d_id][block]["total"] += 1
        if is_rep:
            by_dist_blocks[d_id][block]["repeat"] += 1

    clusters_by_dist: Dict[str, int] = defaultdict(int)
    for clu in db.scalars(select(GrievanceCluster)).all():
        if department_id and clu.department_id != department_id:
            continue
        clusters_by_dist[clu.district_id] += 1

    intv_by_dist: Dict[str, int] = defaultdict(int)
    for iv in db.scalars(select(Intervention)).all():
        if department_id and iv.department_id != department_id:
            continue
        if iv.status in (InterventionStatus.ACCEPTED, InterventionStatus.IN_PROGRESS, InterventionStatus.COMPLETED):
            intv_by_dist[iv.district_id] += 1

    features: List[DistrictGeoFeature] = []
    for d in districts:
        tot = by_dist_total[d.id]
        rep = by_dist_rep[d.id]
        top_cats = [
            {"category": k, "count": v}
            for k, v in sorted(by_dist_cats[d.id].items(), key=lambda kv: kv[1], reverse=True)[:4]
        ]
        blocks = [
            {"block": bk, "total": bv["total"], "repeat": bv["repeat"]}
            for bk, bv in sorted(
                by_dist_blocks[d.id].items(), key=lambda kv: kv[1]["total"], reverse=True
            )[:5]
        ]
        features.append(
            DistrictGeoFeature(
                district_id=d.id,
                code=d.code,
                name_en=d.name_en,
                name_hi=d.name_hi,
                division=d.division,
                centroid_lat=d.centroid_lat,
                centroid_lng=d.centroid_lng,
                boundary_polygon=d.boundary_polygon,
                total_grievances=tot,
                repeat_grievances=rep,
                repeat_rate_pct=round((rep / tot) * 100, 1) if tot else 0.0,
                active_clusters=clusters_by_dist[d.id],
                verified_interventions=intv_by_dist[d.id],
                top_categories=top_cats,
                block_hotspots=blocks,
            )
        )

    return GeographicHotspotsResponse(
        is_demo_data=True,
        map_precision_disclaimer="ILLUSTRATIVE MAP: District polygons are simplified demonstration boundaries aggregated at district/block level. Individual complainant locations are never exposed.",
        districts=sorted(features, key=lambda f: f.total_grievances, reverse=True),
    )


def get_impact_tracker(
    db: Session,
    *,
    department_id: Optional[str] = None,
    district_id: Optional[str] = None,
) -> ImpactTrackerResponse:
    """Compute before/after intervention repeat-complaint comparison with baseline caveats."""
    stmt = (
        select(Intervention)
        .options(
            joinedload(Intervention.department),
            joinedload(Intervention.district),
            joinedload(Intervention.updates),
        )
        .order_by(Intervention.created_at.desc())
    )
    if department_id:
        stmt = stmt.where(Intervention.department_id == department_id)
    if district_id:
        stmt = stmt.where(Intervention.district_id == district_id)

    interventions = list(db.scalars(stmt).unique().all())
    now = datetime.now(timezone.utc)
    records: List[ImpactRecord] = []

    for iv in interventions:
        ref_start = iv.started_at or iv.created_at
        if ref_start.tzinfo is None:
            ref_start = ref_start.replace(tzinfo=timezone.utc)
        days_elapsed = max(0, (now - ref_start).days)
        change_pct = None
        if iv.baseline_repeat_count > 0 and iv.post_repeat_count is not None:
            change_pct = round(
                ((iv.post_repeat_count - iv.baseline_repeat_count) / iv.baseline_repeat_count)
                * 100,
                1,
            )
        ev_summary = (
            iv.updates[-1].notes
            if iv.updates
            else "Awaiting initial field verification update."
        )
        records.append(
            ImpactRecord(
                intervention_id=iv.id,
                title=iv.title,
                department_name=iv.department.name_en,
                district_name=iv.district.name_en,
                status=iv.status,
                baseline_repeat_count=iv.baseline_repeat_count,
                post_repeat_count=iv.post_repeat_count,
                change_pct=change_pct,
                control_baseline_change_pct=iv.control_baseline_change_pct,
                days_elapsed=days_elapsed,
                monitoring_period_days=iv.monitoring_period_days,
                evidence_summary=ev_summary,
                analytical_caveat="Observed reduction must be weighed against seasonal demand, reporting access, and control-district baseline trends; correlation does not establish causation.",
            )
        )

    return ImpactTrackerResponse(
        is_demo_data=True,
        causation_disclaimer="ANALYTICAL CAVEAT: Correlation does not establish causation. Decreases in complaint volume may also reflect seasonal shifts, awareness, or reporting friction; always pair metrics with field verification.",
        records=records,
    )
