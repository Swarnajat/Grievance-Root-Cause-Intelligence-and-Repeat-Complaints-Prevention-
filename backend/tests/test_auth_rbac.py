"""Authentication, RBAC, and horizontal department/district scoping tests."""

from __future__ import annotations

from tests.conftest import login_as


def test_unauthenticated_requests_rejected(client):
    for path in [
        "/api/v1/dashboard/overview",
        "/api/v1/grievances",
        "/api/v1/root-causes",
        "/api/v1/audit-logs",
    ]:
        resp = client.get(path)
        assert resp.status_code == 401


def test_invalid_login_rejected(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "state.admin", "password": "WrongPassword123"},
    )
    assert resp.status_code == 401


def test_department_officer_scoped_to_phe_only(client):
    headers = login_as(client, "phe.officer")
    resp = client.get("/api/v1/grievances?page_size=20", headers=headers)
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) > 0
    assert all(item["department_name"] == "Public Health Engineering" for item in items)

    # Cannot review a non-PHE hypothesis
    admin_headers = login_as(client, "state.admin")
    all_hyps = client.get("/api/v1/root-causes", headers=admin_headers).json()
    non_phe = next(h for h in all_hyps if h["department_name"] != "Public Health Engineering")

    forbidden = client.post(
        f"/api/v1/root-causes/{non_phe['id']}/review",
        headers=headers,
        json={"decision": "accept", "justification": "Cross-dept attempt should be blocked."},
    )
    assert forbidden.status_code == 403


def test_district_officer_scoped_to_sehore_only(client):
    headers = login_as(client, "sehore.collector")
    resp = client.get("/api/v1/grievances?page_size=20", headers=headers)
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) > 0
    assert all("Sehore" in item["district_name"] for item in items)


def test_auditor_is_read_only_and_can_read_audit_logs(client):
    headers = login_as(client, "state.auditor")
    audit_resp = client.get("/api/v1/audit-logs", headers=headers)
    assert audit_resp.status_code == 200
    assert len(audit_resp.json()) >= 1

    hyps = client.get("/api/v1/root-causes", headers=headers).json()
    assert len(hyps) > 0
    mut_resp = client.post(
        f"/api/v1/root-causes/{hyps[0]['id']}/review",
        headers=headers,
        json={"decision": "accept", "justification": "Auditor should not mutate."},
    )
    assert mut_resp.status_code == 403


def test_data_analyst_cannot_review_hypotheses_or_read_audit_logs(client):
    headers = login_as(client, "data.analyst")
    assert client.get("/api/v1/audit-logs", headers=headers).status_code == 403
    hyps = client.get("/api/v1/root-causes", headers=headers).json()
    assert (
        client.post(
            f"/api/v1/root-causes/{hyps[0]['id']}/review",
            headers=headers,
            json={"decision": "accept", "justification": "Analyst cannot verify."},
        ).status_code
        == 403
    )
