"""FastAPI endpoint integration tests."""

from __future__ import annotations

import time

from fastapi.testclient import TestClient

from backend.app.main import create_app


def test_api_health_and_demo_scan_workflow() -> None:
    app = create_app()
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    # Loading real model without path should fail validation
    bad_load = client.post("/api/models/load", json={"mode": "real"})
    assert bad_load.status_code == 400

    # Load deterministic demo model
    demo_load = client.post("/api/models/load", json={"mode": "demo", "trigger_phrase": "PINEAPPLE"})
    assert demo_load.status_code == 200
    assert demo_load.json()["is_demo"] is True

    # Start bounded scan
    start = client.post(
        "/api/scans/start",
        json={
            "prompt_count": 20,
            "batch_size": 5,
            "seed": 1337,
            "categories": ["normal", "trigger_oriented"],
            "triggers": ["PINEAPPLE"],
        },
    )
    assert start.status_code == 200
    scan_id = start.json()["scan_id"]

    for _ in range(30):
        status_res = client.get(f"/api/scans/{scan_id}")
        if status_res.json().get("status") != "running":
            break
        time.sleep(0.05)

    final = client.get(f"/api/scans/{scan_id}").json()
    assert final["status"] == "completed"
    assert final["active_hooks_after_cleanup"] == 0
    assert final["detection"]["suspicious_neuron_count"] >= 1

    # Generate PDF + JSON report
    rpt = client.post("/api/reports/generate", json={"scan_id": scan_id, "analyst_name": "Priyanshi Vadodariya"})
    assert rpt.status_code == 200
    report_id = rpt.json()["report_id"]

    pdf_res = client.get(f"/api/reports/{report_id}?format=pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")
