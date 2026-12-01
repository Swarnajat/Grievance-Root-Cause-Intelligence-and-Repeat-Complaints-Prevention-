"""Performance benchmarks for dashboard aggregation, pagination, and bulk CSV import."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

from tests.conftest import login_as


def test_dashboard_and_pagination_latency(client):
    headers = login_as(client, "state.admin")

    t0 = time.perf_counter()
    dash = client.get("/api/v1/dashboard/overview", headers=headers)
    dash_ms = (time.perf_counter() - t0) * 1000
    assert dash.status_code == 200
    assert dash_ms < 1500, f"Dashboard took {dash_ms:.1f}ms"

    t1 = time.perf_counter()
    page = client.get("/api/v1/grievances?page=2&page_size=50", headers=headers)
    page_ms = (time.perf_counter() - t1) * 1000
    assert page.status_code == 200
    assert page_ms < 1000, f"Pagination took {page_ms:.1f}ms"


def test_bulk_csv_import_100_rows_benchmark(client):
    headers = login_as(client, "data.analyst")
    lines = ["grievance_id,grievance_description,department,district,status"]
    for i in range(100):
        lines.append(
            f"MP181-BULK-{i:04d},Irregular drinking water supply in cluster {i} village tap dry,PHE,SEHORE,open"
        )
    payload = "\n".join(lines).encode("utf-8")

    t0 = time.perf_counter()
    resp = client.post(
        "/api/v1/data/import",
        headers=headers,
        files={"file": ("bulk_100.csv", payload, "text/csv")},
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert resp.status_code == 200
    assert resp.json()["valid_rows"] == 100
    assert elapsed_ms < 8000, f"Bulk import took {elapsed_ms:.1f}ms"


def test_concurrent_dashboard_requests(client):
    headers = login_as(client, "state.admin")

    def _hit():
        return client.get("/api/v1/dashboard/overview", headers=headers).status_code

    with ThreadPoolExecutor(max_workers=6) as pool:
        statuses = list(pool.map(lambda _: _hit(), range(12)))
    assert all(s == 200 for s in statuses)
