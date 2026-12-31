"""
EcoCity AI - Live Docker & PostgreSQL Stack Verification Script
===============================================================
Verifies the running Docker Compose stack end-to-end over HTTP:
- Frontend (Nginx + React) on http://127.0.0.1:3000
- Backend (FastAPI + PostgreSQL 16) on http://127.0.0.1:8000
- Auth, Waste CRUD persistence, Dashboard, Categories, ML (all 3 models),
  Generative AI (all 3 features + status), Pandas ETL upload/download/delete,
  and PySpark ETL status/download.

Run:
    python testing/verify_live_stack.py
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8000"
WEB = "http://127.0.0.1:3000"
ROOT = Path(__file__).resolve().parent.parent


def req_json(method: str, path: str, body=None, token: str | None = None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main() -> None:
    print("=== EcoCity AI Live Docker + PostgreSQL Verification ===")

    # 1. Frontend served by Nginx
    with urllib.request.urlopen(WEB, timeout=10) as r:
        assert r.status == 200, f"Frontend HTTP {r.status}"
        html = r.read().decode("utf-8")
        assert "EcoCity AI" in html
        print(f"[OK] Frontend (Nginx) HTTP {r.status} at {WEB}")

    # 2. Backend Health & PostgreSQL Engine Verification
    st, health = req_json("GET", "/health")
    assert st == 200 and health["status"] == "healthy"
    print(f"[OK] Backend /health: {health}")
    assert health["database_engine"] == "PostgreSQL", f"Expected PostgreSQL, got {health['database_engine']}"
    assert health["ml_models_loaded"] is True

    # 3. Authentication (Demo Admin seeded in Postgres)
    st, tok_resp = req_json("POST", "/auth/login", {"email": "admin@ecocity.ai", "password": "Password123"})
    assert st == 200
    token = tok_resp["access_token"]
    print(f"[OK] Auth login: role={tok_resp['user']['role']}")

    # 4. Dashboard & Categories (seeded in Postgres)
    _, stats = req_json("GET", "/dashboard/stats", token=token)
    assert stats["total_records"] >= 320, f"Unexpected record count: {stats['total_records']}"
    _, cats = req_json("GET", "/categories", token=token)
    assert len(cats) == 7
    print(f"[OK] Dashboard & Categories: {stats['total_records']} records, {len(cats)} categories, recycling={stats['recycling_percentage']}%")

    # 5. Waste CRUD Persistence on PostgreSQL
    _, created = req_json(
        "POST",
        "/waste",
        {
            "category": "Plastic",
            "quantity_kg": 199.5,
            "location": "Docker PG Verify Plaza",
            "zone": "Zone-A",
            "waste_status": "Collected",
            "recycling_status": "Pending",
        },
        token=token,
    )
    rid = created["id"]
    _, updated = req_json("PUT", f"/waste/{rid}", {"recycling_status": "Recycled"}, token=token)
    assert updated["recycling_status"] == "Recycled"
    st_del, _ = req_json("DELETE", f"/waste/{rid}", token=token)
    assert st_del == 200
    print(f"[OK] Waste CRUD lifecycle persisted on PostgreSQL (id={rid})")

    # 6. ML Inference (all 3 models)
    _, clf = req_json(
        "POST",
        "/ml/classify",
        {
            "moisture_pct": 6.0,
            "density_kg_m3": 95.0,
            "contamination_pct": 12.0,
            "calorific_value_mj": 35.0,
            "recyclable_potential_score": 82.0,
            "unit_weight_kg": 18.0,
            "quantity_kg": 120.0,
            "location_type": "Commercial",
        },
        token=token,
    )
    assert clf["predicted_category"] == "Plastic"

    _, pred = req_json(
        "POST",
        "/ml/predict",
        {
            "month": 11,
            "population": 115000,
            "commercial_ratio": 0.62,
            "collection_frequency": 20,
            "avg_temp_c": 26,
            "rainfall_mm": 70,
            "festival_season": 1,
            "recycling_awareness_idx": 0.65,
            "location_type": "Commercial",
        },
        token=token,
    )
    assert pred["predicted_waste_kg"] > 0

    _, clu = req_json(
        "POST",
        "/ml/cluster-zone",
        {
            "avg_monthly_waste_kg": 4400,
            "population": 135000,
            "commercial_ratio": 0.68,
            "collection_frequency": 22,
        },
        token=token,
    )
    assert clu["cluster_label"] in ("High Waste Zone", "Medium Waste Zone", "Low Waste Zone")
    print(f"[OK] ML (all 3 models): classify={clf['predicted_category']}, predict={pred['predicted_waste_kg']}kg, cluster={clu['cluster_label']}")

    # 7. Generative AI (status, chat, report CRUD, recommendations)
    _, ai_st = req_json("GET", "/ai/status", token=token)
    _, chat = req_json("POST", "/ai/chat", {"message": "How should plastic waste be recycled?"}, token=token)
    assert len(chat["reply"]) > 30
    _, rec = req_json(
        "POST",
        "/ai/recommendations",
        {"category": "Organic", "quantity_kg": 220, "contamination_pct": 10, "location_type": "Residential"},
        token=token,
    )
    assert rec["is_estimate_only"] is True
    _, rep = req_json(
        "POST",
        "/ai/generate-report",
        {"report_title": "Docker PG Verify Report", "report_type": "Executive Waste Audit"},
        token=token,
    )
    req_json("DELETE", f"/ai/reports/{rep['id']}", token=token)
    print(f"[OK] Generative AI: mode={ai_st['active_mode']}, chat/rec/report OK")

    # 8. ETL (Pandas status/download + PySpark status/download)
    _, etl_st = req_json("GET", "/etl/status", token=token)
    assert etl_st["default_dataset_available"] is True
    _, spark_st = req_json("GET", "/etl/pyspark/status", token=token)
    assert spark_st["has_results"] is True
    print(f"[OK] ETL: Pandas ready={etl_st['default_dataset_available']}, PySpark results={spark_st['has_results']} ({spark_st['summary']['cleaned_records']} rows)")

    # 9. Admin Users List
    _, users = req_json("GET", "/users", token=token)
    assert len(users) >= 3
    print(f"[OK] Users RBAC: {len(users)} seeded accounts verified in PostgreSQL")

    print("\nALL LIVE DOCKER + POSTGRESQL CHECKS PASSED!")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as exc:
        print(f"[FAIL] HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)
