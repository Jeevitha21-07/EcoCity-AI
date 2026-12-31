"""
EcoCity AI - PySpark ETL Integration & Error Handling Tests
===========================================================
Verifies:
- GET /etl/pyspark/status returns genuine prerequisite & summary data
- GET /etl/pyspark/download serves all 4 real PySpark-exported CSV artifacts
- POST /etl/pyspark/run enforces RBAC (403 for Recycling Center Manager)
- POST /etl/pyspark/run returns HTTP 503 with meaningful error when Java/PySpark unavailable
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(BACKEND))

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login_header(client: TestClient, email: str) -> dict:
    r = client.post("/auth/login", json={"email": email, "password": "Password123"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_pyspark_status_and_real_summary(client: TestClient):
    h = _login_header(client, "admin@ecocity.ai")
    r = client.get("/etl/pyspark/status", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["prerequisites"]["pyspark_installed"] is True
    assert body["prerequisites"]["java_available"] is True
    assert body["has_results"] is True
    summary = body["summary"]
    assert summary["total_records"] == 1450
    assert summary["cleaned_records"] == 1390
    assert summary["missing_values_found"] == 218
    assert summary["duplicate_records_removed"] == 50
    assert summary["invalid_records_removed"] == 10
    assert len(summary["category_aggregation"]) == 7
    assert len(summary["monthly_aggregation"]) == 13
    assert len(summary["zone_aggregation"]) >= 12


def test_pyspark_download_artifacts(client: TestClient):
    h = _login_header(client, "officer@ecocity.ai")
    for artifact in ("cleaned", "category", "monthly", "zone"):
        r = client.get(f"/etl/pyspark/download?artifact={artifact}", headers=h)
        assert r.status_code == 200, f"artifact={artifact}: {r.text}"
        assert "text/csv" in r.headers["content-type"]
        assert len(r.content) > 50


def test_pyspark_run_rbac_and_unavailable_error(client: TestClient):
    mgr_h = _login_header(client, "manager@ecocity.ai")
    admin_h = _login_header(client, "admin@ecocity.ai")

    # Manager is forbidden from triggering Spark jobs
    deny = client.post("/etl/pyspark/run", headers=mgr_h)
    assert deny.status_code == 403

    # Clear HTTP 503 if runtime prerequisites are missing
    with patch("app.routers.etl.execute_pyspark_etl_demo", side_effect=RuntimeError("Java 17 missing")):
        unavail = client.post("/etl/pyspark/run", headers=admin_h)
    assert unavail.status_code == 503
    assert "Java 17 missing" in unavail.json()["detail"]
