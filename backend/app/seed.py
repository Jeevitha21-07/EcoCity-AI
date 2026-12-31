"""
Idempotent database seeding script.
Populates:
1. 3 default user accounts (one per RBAC role)
2. 7 WasteCategories metadata rows
3. Realistic WasteRecords, CollectionRecords, and RecyclingRecords
   loaded directly from dataset/waste_management_clean.csv (synthetic, SEED=42)
   so the dashboard immediately displays rich, live DB-backed analytics.
"""

from __future__ import annotations

import logging
from datetime import datetime

import pandas as pd
from sqlalchemy.orm import Session

from app.auth.security import hash_password
from app.config import settings
from app.models import (
    CollectionRecord,
    RecyclingRecord,
    User,
    WasteCategory,
    WasteRecord,
)

logger = logging.getLogger("ecocity.seed")

DEFAULT_CATEGORIES = [
    {
        "name": "Organic",
        "is_recyclable": True,
        "recycling_rate_target": 75.0,
        "disposal_method": "Aerobic composting or anaerobic biogas digestion",
        "color_hex": "#15803d",
        "description": "Biodegradable food scraps, market residue, and garden trimmings.",
    },
    {
        "name": "Plastic",
        "is_recyclable": True,
        "recycling_rate_target": 70.0,
        "disposal_method": "Resin sorting (PET/HDPE), washing, and mechanical recycling",
        "color_hex": "#0ea5e9",
        "description": "Rigid containers, packaging films, PET bottles, and polymers.",
    },
    {
        "name": "Paper",
        "is_recyclable": True,
        "recycling_rate_target": 80.0,
        "disposal_method": "Dry sorting, baling, and de-inking pulping mill",
        "color_hex": "#f59e0b",
        "description": "Office paper, newsprint, cardboard cartons, and kraft packaging.",
    },
    {
        "name": "Metal",
        "is_recyclable": True,
        "recycling_rate_target": 88.0,
        "disposal_method": "Magnetic/eddy-current separation and closed-loop smelting",
        "color_hex": "#64748b",
        "description": "Aluminum cans, steel scrap, ferrous drums, and copper wiring.",
    },
    {
        "name": "Glass",
        "is_recyclable": True,
        "recycling_rate_target": 82.0,
        "disposal_method": "Color sorting, crushing into cullet, and furnace remelting",
        "color_hex": "#14b8a6",
        "description": "Beverage bottles, jars, and recyclable container glass.",
    },
    {
        "name": "Electronic",
        "is_recyclable": True,
        "recycling_rate_target": 65.0,
        "disposal_method": "Authorized e-waste depollution and metal recovery",
        "color_hex": "#8b5cf6",
        "description": "Computers, circuit boards, appliances, cables, and batteries.",
    },
    {
        "name": "General Waste",
        "is_recyclable": False,
        "recycling_rate_target": 20.0,
        "disposal_method": "Recovery pre-screen, then WtE or engineered landfill",
        "color_hex": "#9ca3af",
        "description": "Residual non-recyclable mixed waste after source segregation.",
    },
]

DEMO_USERS = [
    {
        "full_name": "Aarav Sharma",
        "email": "admin@ecocity.ai",
        "password": "Password123",
        "role": "Administrator",
        "department": "City Sustainability Command",
    },
    {
        "full_name": "Priya Nair",
        "email": "officer@ecocity.ai",
        "password": "Password123",
        "role": "Waste Management Officer",
        "department": "Municipal Collection Operations",
    },
    {
        "full_name": "Rohan Verma",
        "email": "manager@ecocity.ai",
        "password": "Password123",
        "role": "Recycling Center Manager",
        "department": "Central MRF & Recycling Hub",
    },
]


def seed_database(db: Session) -> None:
    # 1. Seed Waste Categories
    if db.query(WasteCategory).count() == 0:
        for item in DEFAULT_CATEGORIES:
            db.add(WasteCategory(**item))
        db.commit()
        logger.info("Seeded %d waste categories.", len(DEFAULT_CATEGORIES))

    # 2. Seed Demo Users
    if db.query(User).count() == 0:
        for u in DEMO_USERS:
            db.add(
                User(
                    full_name=u["full_name"],
                    email=u["email"],
                    password_hash=hash_password(u["password"]),
                    role=u["role"],
                    department=u["department"],
                    is_active=True,
                )
            )
        db.commit()
        logger.info("Seeded %d default demo users.", len(DEMO_USERS))

    # 3. Seed WasteRecords from cleaned CSV (load 280 recent records for fast, rich charts)
    if db.query(WasteRecord).count() == 0:
        clean_csv = settings.DATASET_DIR / "waste_management_clean.csv"
        admin = db.query(User).filter(User.email == "admin@ecocity.ai").first()
        admin_id = admin.id if admin else None

        if clean_csv.exists():
            df = pd.read_csv(clean_csv)
            df["collection_date_dt"] = pd.to_datetime(df["collection_date"], errors="coerce")
            df = df.dropna(subset=["collection_date_dt"]).sort_values("collection_date_dt", ascending=False)
            sample = df.head(320).reset_index(drop=True)

            created_records = []
            for idx, row in sample.iterrows():
                code = str(row["waste_code"])
                rec = WasteRecord(
                    waste_code=code,
                    category=str(row["category"]),
                    quantity_kg=round(float(row["quantity_kg"]), 2),
                    location=str(row["location"]),
                    zone=str(row["zone"]),
                    location_type=str(row.get("location_type", "Mixed")),
                    collection_date=row["collection_date_dt"].date(),
                    waste_status=str(row["waste_status"]),
                    recycling_status=str(row["recycling_status"]),
                    moisture_pct=float(row.get("moisture_pct", 15.0)),
                    density_kg_m3=float(row.get("density_kg_m3", 260.0)),
                    contamination_pct=float(row.get("contamination_pct", 12.0)),
                    calorific_value_mj=float(row.get("calorific_value_mj", 12.0)),
                    recyclable_potential_score=float(row.get("recyclable_potential_score", 72.0)),
                    unit_weight_kg=float(row.get("unit_weight_kg", 24.0)),
                    notes="Seeded from ETL-cleaned synthetic dataset (SEED=42).",
                    created_by=admin_id,
                )
                db.add(rec)
                created_records.append(rec)

            db.commit()

            # Add sample linked CollectionRecords & RecyclingRecords for relational integrity
            for i, rec in enumerate(created_records[:40]):
                db.add(
                    CollectionRecord(
                        waste_record_id=rec.id,
                        vehicle_id=f"EV-TRK-{(i % 8) + 1:02d}",
                        collector_name=["Vikram S.", "Meera K.", "Arjun P.", "Deepa R."][i % 4],
                        route_name=f"{rec.zone} Corridor Route",
                        collected_at=datetime.utcnow(),
                        distance_km=round(8.5 + (i % 12) * 1.4, 1),
                        fuel_liters=round(2.1 + (i % 6) * 0.45, 2),
                        status="Completed",
                    )
                )
                if rec.recycling_status in ("Recycled", "Composted"):
                    yield_factor = 0.86 if rec.recycling_status == "Recycled" else 0.78
                    db.add(
                        RecyclingRecord(
                            waste_record_id=rec.id,
                            facility_name="EcoCity Central MRF" if rec.recycling_status == "Recycled" else "GreenBio Compost Plant",
                            processed_quantity_kg=rec.quantity_kg,
                            recovered_quantity_kg=round(rec.quantity_kg * yield_factor, 2),
                            method="Mechanical Sorting & Recovery" if rec.recycling_status == "Recycled" else "Aerobic Windrow Composting",
                            verified_by="Rohan Verma",
                        )
                    )
            db.commit()
            logger.info("Seeded %d waste records from waste_management_clean.csv.", len(created_records))
