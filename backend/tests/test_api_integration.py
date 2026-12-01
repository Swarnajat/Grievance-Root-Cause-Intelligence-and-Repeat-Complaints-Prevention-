"""End-to-end API integration tests across all modules."""

from __future__ import annotations

from tests.conftest import login_as


def test_dashboard_overview_and_kpi_definitions(client):
    headers = login_as(client, "state.admin")
    resp = client.get("/api/v1/dashboard/overview", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["is_demo_data"] is True
    assert len(body["kpis"]) == 8
    for kpi in body["kpis"]:
        assert kpi["definition"]
        assert kpi["calculation_method"]
        assert kpi["provenance"] == "DEMO DATA"
    total_kpi = next(k for k in body["kpis"] if k["key"] == "total_grievances")
    assert total_kpi["value"] >= 900


def test_phe_showcase_cluster_and_officer_review_workflow(client):
    headers = login_as(client, "state.admin")
    clusters = client.get("/api/v1/clusters", headers=headers).json()
    phe = next(c for c in clusters if c["cluster_code"] == "CLU-SEHORE-PHE-01")
    assert phe["grievance_count"] == 420
    assert phe["unique_locality_count"] == 12
    assert phe["time_window_days"] == 60

    hyps = client.get(f"/api/v1/root-causes?cluster_id={phe['id']}", headers=headers).json()
    assert len(hyps) == 3
    pending_h = next(h for h in hyps if h["verification_status"] == "pending_verification")

    review_resp = client.post(
        f"/api/v1/root-causes/{pending_h['id']}/review",
        headers=headers,
        json={
            "decision": "amend",
            "amended_description": "Verified feeder voltage instability plus starter relay trip during evening hours.",
            "justification": "DISCOM feeder sheet confirmed 14 voltage dips in 30 days.",
        },
    )
    assert review_resp.status_code == 200
    updated = review_resp.json()
    assert updated["verification_status"] == "verified_by_officer"
    assert len(updated["reviews"]) >= 1

    # Report export works
    report_resp = client.get(f"/api/v1/root-causes/{pending_h['id']}/report", headers=headers)
    assert report_resp.status_code == 200
    assert "JAN-DRISHTI AI" in report_resp.text


def test_interventions_repeat_geo_and_impact_endpoints(client):
    headers = login_as(client, "state.admin")

    repeat = client.get("/api/v1/analytics/repeat-complaints", headers=headers)
    assert repeat.status_code == 200
    assert len(repeat.json()["breakdown"]) == 5

    geo = client.get("/api/v1/analytics/geographic-hotspots", headers=headers)
    assert geo.status_code == 200
    assert len(geo.json()["districts"]) == 10

    impact = client.get("/api/v1/analytics/impact-tracker", headers=headers)
    assert impact.status_code == 200
    assert "Correlation does not establish causation" in impact.json()["causation_disclaimer"]

    intv_list = client.get("/api/v1/interventions", headers=headers).json()
    assert len(intv_list) >= 4

    patch = client.patch(
        f"/api/v1/interventions/{intv_list[0]['id']}",
        headers=headers,
        json={
            "status": "in_progress",
            "notes": "Pump shaft replaced; 30-day monitoring ongoing.",
            "evidence_reference": "PHE-SEHORE-LOG-2026",
        },
    )
    assert patch.status_code == 200
    assert patch.json()["status"] == "in_progress"
