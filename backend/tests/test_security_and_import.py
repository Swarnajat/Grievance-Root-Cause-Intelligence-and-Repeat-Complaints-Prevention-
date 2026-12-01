"""Security, malicious upload, SQL injection resilience, and CSV import tests."""

from __future__ import annotations

from tests.conftest import login_as


def test_csv_import_redacts_pii_and_neutralizes_formulas(client):
    headers = login_as(client, "data.analyst")
    csv_payload = (
        "grievance_id,grievance_description,department,district,block,village_or_ward,status,repeat_indicator\n"
        'MP181-TEST-7701,"=CMD|calc My name is Amit Patel phone 9876543210 Aadhaar 1111 2222 3333 no water",PHE,SEHORE,Sehore Rural,Bilquisganj,open,true\n'
    ).encode("utf-8")

    resp = client.post(
        "/api/v1/data/import",
        headers=headers,
        files={"file": ("valid_import.csv", csv_payload, "text/csv")},
    )
    assert resp.status_code == 200, resp.text
    job = resp.json()
    assert job["valid_rows"] == 1
    assert job["pii_fields_redacted"] >= 2

    # Verify stored record has scrubbed PII and neutralized formula prefix
    admin_headers = login_as(client, "state.admin")
    g_resp = client.get("/api/v1/grievances?search=MP181-TEST-7701", headers=admin_headers)
    assert g_resp.status_code == 200
    item = g_resp.json()["items"][0]
    assert "9876543210" not in item["redacted_description"]
    assert "1111 2222 3333" not in item["redacted_description"]
    assert item["redacted_description"].startswith("'=")


def test_malicious_and_invalid_uploads_rejected(client):
    headers = login_as(client, "state.admin")

    # Non-CSV extension
    bad_ext = client.post(
        "/api/v1/data/import",
        headers=headers,
        files={"file": ("exploit.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Missing required columns
    bad_cols = client.post(
        "/api/v1/data/import",
        headers=headers,
        files={"file": ("bad.csv", b"foo,bar\n1,2\n", "text/csv")},
    )
    assert bad_cols.status_code == 400


def test_sql_injection_payload_in_search_is_harmless(client):
    headers = login_as(client, "state.admin")
    resp = client.get(
        "/api/v1/grievances?search=' OR 1=1; DROP TABLE grievances; --",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


def test_csrf_mismatch_is_blocked(client):
    headers = login_as(client, "state.admin")
    bad_headers = {
        "Authorization": headers["Authorization"],
        "X-CSRF-Token": "tampered-csrf-token",
    }
    hyps = client.get("/api/v1/root-causes", headers=headers).json()
    resp = client.post(
        f"/api/v1/root-causes/{hyps[0]['id']}/review",
        headers=bad_headers,
        json={"decision": "accept", "justification": "Should fail CSRF check."},
    )
    assert resp.status_code == 403
