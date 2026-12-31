"""
EcoCity AI - Automated End-to-End API Test Suite (pytest + FastAPI TestClient)
Run:
    pytest testing/test_api.py -v
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from uuid import uuid4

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


def _login(client: TestClient, email: str, password: str = "Password123") -> str:
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_health_endpoint(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "healthy"
    assert data["ml_models_loaded"] is True


def test_auth_login_and_me(client: TestClient):
    token = _login(client, "admin@ecocity.ai")
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["role"] == "Administrator"


def test_auth_register_and_invalid_password(client: TestClient):
    email = f"test_{uuid4().hex[:6]}@ecocity.ai"
    bad = client.post(
        "/auth/register",
        json={"full_name": "Weak Pass", "email": email, "password": "short"},
    )
    assert bad.status_code == 422

    ok = client.post(
        "/auth/register",
        json={
            "full_name": "QA Tester",
            "email": email,
            "password": "Password123",
            "role": "Waste Management Officer",
        },
    )
    assert ok.status_code == 201
    assert "access_token" in ok.json()


def test_waste_crud_and_rbac(client: TestClient):
    admin_tok = _login(client, "admin@ecocity.ai")
    mgr_tok = _login(client, "manager@ecocity.ai")
    ah = {"Authorization": f"Bearer {admin_tok}"}
    mh = {"Authorization": f"Bearer {mgr_tok}"}

    # Create
    create = client.post(
        "/waste",
        headers=ah,
        json={
            "category": "Plastic",
            "quantity_kg": 185.5,
            "location": "Test Eco Plaza",
            "zone": "Zone-A",
            "waste_status": "Collected",
            "recycling_status": "Pending",
        },
    )
    assert create.status_code == 201, create.text
    rec_id = create.json()["id"]

    # Read
    get_one = client.get(f"/waste/{rec_id}", headers=ah)
    assert get_one.status_code == 200
    assert get_one.json()["quantity_kg"] == 185.5

    # Manager cannot delete (RBAC enforced)
    deny_del = client.delete(f"/waste/{rec_id}", headers=mh)
    assert deny_del.status_code == 403

    # Manager CAN update recycling status
    mgr_upd = client.put(f"/waste/{rec_id}", headers=mh, json={"recycling_status": "Recycled"})
    assert mgr_upd.status_code == 200
    assert mgr_upd.json()["recycling_status"] == "Recycled"

    # Admin deletes cleanly
    ok_del = client.delete(f"/waste/{rec_id}", headers=ah)
    assert ok_del.status_code == 200


def test_dashboard_endpoints(client: TestClient):
    tok = _login(client, "admin@ecocity.ai")
    h = {"Authorization": f"Bearer {tok}"}

    stats = client.get("/dashboard/stats", headers=h)
    assert stats.status_code == 200
    assert stats.json()["total_records"] > 0
    assert "category_totals" in stats.json()

    charts = client.get("/dashboard/charts", headers=h)
    assert charts.status_code == 200
    assert len(charts.json()["category_distribution"]) >= 5


def test_ml_endpoints(client: TestClient):
    tok = _login(client, "officer@ecocity.ai")
    h = {"Authorization": f"Bearer {tok}"}

    clf = client.post(
        "/ml/classify",
        headers=h,
        json={
            "moisture_pct": 6.0,
            "density_kg_m3": 95.0,
            "contamination_pct": 12.0,
            "calorific_value_mj": 35.0,
            "recyclable_potential_score": 82.0,
            "unit_weight_kg": 18.0,
            "quantity_kg": 120.0,
            "location_type": "Commercial",
        },
    )
    assert clf.status_code == 200
    assert clf.json()["predicted_category"] == "Plastic"
    assert clf.json()["confidence_score"] > 0.5

    pred = client.post(
        "/ml/predict",
        headers=h,
        json={
            "month": 11,
            "population": 110000,
            "commercial_ratio": 0.55,
            "collection_frequency": 18,
            "avg_temp_c": 24,
            "rainfall_mm": 60,
            "festival_season": 1,
            "recycling_awareness_idx": 0.65,
            "location_type": "Commercial",
        },
    )
    assert pred.status_code == 200
    assert pred.json()["predicted_waste_kg"] > 0

    ev = client.get("/ml/evaluation", headers=h)
    assert ev.status_code == 200
    ev_data = ev.json()
    assert 0 < ev_data["classification"]["accuracy"] <= 1.0
    assert "r2_score" in ev_data["regression"]
    assert ev_data["clustering"]["n_clusters"] == 3


def test_ai_endpoints(client: TestClient):
    tok = _login(client, "admin@ecocity.ai")
    h = {"Authorization": f"Bearer {tok}"}

    chat = client.post("/ai/chat", headers=h, json={"message": "How should plastic waste be recycled?"})
    assert chat.status_code == 200
    assert len(chat.json()["reply"]) > 40

    rec = client.post(
        "/ai/recommendations",
        headers=h,
        json={"category": "Electronic", "quantity_kg": 80, "contamination_pct": 15, "location_type": "Commercial"},
    )
    assert rec.status_code == 200
    assert rec.json()["estimated_recovery_kg"] > 0

    rep = client.post(
        "/ai/generate-report",
        headers=h,
        json={"report_title": "Pytest Sustainability Audit", "report_type": "Executive Waste Audit"},
    )
    assert rep.status_code == 200
    assert "Executive Summary" in rep.json()["content_markdown"]


def test_etl_upload_status_and_download(client: TestClient):
    tok = _login(client, "admin@ecocity.ai")
    h = {"Authorization": f"Bearer {tok}"}

    sample_csv = ROOT / "dataset" / "sample_upload.csv"
    assert sample_csv.exists()

    with open(sample_csv, "rb") as f:
        up = client.post(
            "/etl/upload?load_to_db=false",
            headers=h,
            files={"file": ("sample_upload.csv", f, "text/csv")},
        )
    assert up.status_code == 201, up.text
    job = up.json()
    assert job["status"] == "Completed"
    assert job["total_records"] > 0
    assert job["cleaned_records"] > 0

    st = client.get("/etl/status", headers=h)
    assert st.status_code == 200
    assert st.json()["has_jobs"] is True

    dl = client.get(f"/etl/download?job_id={job['id']}", headers=h)
    assert dl.status_code == 200
    assert "text/csv" in dl.headers["content-type"]


def test_users_rbac(client: TestClient):
    admin_tok = _login(client, "admin@ecocity.ai")
    officer_tok = _login(client, "officer@ecocity.ai")

    assert client.get("/users", headers={"Authorization": f"Bearer {officer_tok}"}).status_code == 403
    r = client.get("/users", headers={"Authorization": f"Bearer {admin_tok}"})
    assert r.status_code == 200
    assert len(r.json()) >= 3


def test_new_capstone_endpoints(client: TestClient):
    tok = _login(client, "admin@ecocity.ai")
    h = {"Authorization": f"Bearer {tok}"}

    # Dashboard categories from DB
    cats = client.get("/dashboard/categories", headers=h)
    assert cats.status_code == 200
    assert len(cats.json()) == 7

    # Live K-Means zone clustering inference
    clu = client.post(
        "/ml/cluster-zone",
        headers=h,
        json={
            "avg_monthly_waste_kg": 4400,
            "population": 135000,
            "commercial_ratio": 0.68,
            "collection_frequency": 22,
        },
    )
    assert clu.status_code == 200
    assert clu.json()["cluster_label"] in ("High Waste Zone", "Medium Waste Zone", "Low Waste Zone")

    # Sample raw CSV download for ETL demo
    sample = client.get("/etl/sample-csv")
    assert sample.status_code == 200
    assert "text/csv" in sample.headers["content-type"]

    # AI report get & delete lifecycle
    rep = client.post(
        "/ai/generate-report",
        headers=h,
        json={"report_title": "Temp Lifecycle Report", "report_type": "Executive Waste Audit"},
    )
    assert rep.status_code == 200
    rep_id = rep.json()["id"]

    fetched = client.get(f"/ai/reports/{rep_id}", headers=h)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == rep_id

    deleted = client.delete(f"/ai/reports/{rep_id}", headers=h)
    assert deleted.status_code == 200


def test_complete_crud_users_categories_reports_etl(client: TestClient):
    admin_h = {"Authorization": f"Bearer {_login(client, 'admin@ecocity.ai')}"}
    officer_h = {"Authorization": f"Bearer {_login(client, 'officer@ecocity.ai')}"}
    mgr_h = {"Authorization": f"Bearer {_login(client, 'manager@ecocity.ai')}"}

    # 1. Users CRUD + RBAC
    temp_email = f"crud_{uuid4().hex[:6]}@ecocity.ai"
    assert (
        client.post(
            "/users",
            headers=officer_h,
            json={"full_name": "Denied", "email": temp_email, "password": "Password123"},
        ).status_code
        == 403
    )
    cu = client.post(
        "/users",
        headers=admin_h,
        json={
            "full_name": "CRUD Test User",
            "email": temp_email,
            "password": "Password123",
            "role": "Recycling Center Manager",
            "department": "QA",
        },
    )
    assert cu.status_code == 201, cu.text
    uid = cu.json()["id"]
    assert client.get(f"/users/{uid}", headers=officer_h).status_code == 403
    assert client.get(f"/users/{uid}", headers=admin_h).status_code == 200
    assert client.put(f"/users/{uid}", headers=admin_h, json={"department": "QA Verified"}).json()["department"] == "QA Verified"
    assert client.delete(f"/users/{uid}", headers=admin_h).status_code == 200
    assert client.get(f"/users/{uid}", headers=admin_h).status_code == 404

    # 2. Waste Categories CRUD + RBAC
    cat_name = f"Textiles-{uuid4().hex[:4]}"
    assert (
        client.post(
            "/categories",
            headers=officer_h,
            json={"name": cat_name, "disposal_method": "Fiber recycling"},
        ).status_code
        == 403
    )
    cc = client.post(
        "/categories",
        headers=admin_h,
        json={
            "name": cat_name,
            "is_recyclable": True,
            "recycling_rate_target": 62.5,
            "disposal_method": "Sorting and fiber recycling",
            "color_hex": "#ec4899",
        },
    )
    assert cc.status_code == 201, cc.text
    cid = cc.json()["id"]
    assert client.get(f"/categories/{cid}", headers=mgr_h).status_code == 200
    assert client.put(f"/categories/{cid}", headers=admin_h, json={"recycling_rate_target": 68.0}).json()["recycling_rate_target"] == 68.0
    assert client.delete(f"/categories/{cid}", headers=admin_h).status_code == 200
    assert client.get(f"/categories/{cid}", headers=admin_h).status_code == 404

    # 3. AI Reports PUT update lifecycle
    rep = client.post(
        "/ai/generate-report",
        headers=admin_h,
        json={"report_title": "Original Audit Title", "report_type": "Executive Waste Audit"},
    )
    assert rep.status_code == 200
    rid = rep.json()["id"]
    upd = client.put(f"/ai/reports/{rid}", headers=admin_h, json={"report_title": "Updated Audit Title"})
    assert upd.status_code == 200
    assert upd.json()["report_title"] == "Updated Audit Title"
    assert client.delete(f"/ai/reports/{rid}", headers=admin_h).status_code == 200

    # 4. ETL Job GET by ID & DELETE + RBAC
    sample_csv = ROOT / "dataset" / "sample_upload.csv"
    with open(sample_csv, "rb") as f:
        up = client.post(
            "/etl/upload?load_to_db=false",
            headers=officer_h,
            files={"file": ("sample_upload.csv", f, "text/csv")},
        )
    assert up.status_code == 201
    jid = up.json()["id"]
    assert client.get(f"/etl/jobs/{jid}", headers=mgr_h).status_code == 200
    assert client.delete(f"/etl/jobs/{jid}", headers=mgr_h).status_code == 403
    assert client.delete(f"/etl/jobs/{jid}", headers=officer_h).status_code == 200
    assert client.get(f"/etl/jobs/{jid}", headers=admin_h).status_code == 404
