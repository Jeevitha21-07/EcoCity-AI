"""
Live database aggregation service powering:
- GET /dashboard/stats
- GET /dashboard/charts
- Generative AI context-aware chatbot
- Generative AI report generator
"""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import WasteCategory, WasteRecord

RECYCLED_STATUSES = {"recycled", "composted"}
PENDING_STATUSES = {"pending", "under sorting"}


def compute_dashboard_stats(db: Session) -> Dict[str, Any]:
    records: List[WasteRecord] = db.query(WasteRecord).all()
    if not records:
        return {
            "total_records": 0,
            "total_waste_collected_kg": 0.0,
            "total_waste_recycled_kg": 0.0,
            "total_pending_waste_kg": 0.0,
            "total_disposed_waste_kg": 0.0,
            "recycling_percentage": 0.0,
            "estimated_co2_saved_kg": 0.0,
            "category_totals": {
                "Organic": 0.0,
                "Plastic": 0.0,
                "Paper": 0.0,
                "Metal": 0.0,
                "Glass": 0.0,
                "Electronic": 0.0,
                "General Waste": 0.0,
            },
            "recent_activities": [],
        }

    total_collected = 0.0
    total_recycled = 0.0
    total_pending = 0.0
    total_disposed = 0.0
    category_totals: Dict[str, float] = defaultdict(float)

    for r in records:
        qty = float(r.quantity_kg or 0.0)
        total_collected += qty
        category_totals[r.category] += qty
        rs = (r.recycling_status or "").strip().lower()
        if rs in RECYCLED_STATUSES:
            total_recycled += qty
        elif rs in PENDING_STATUSES:
            total_pending += qty
        else:
            total_disposed += qty

    recycling_pct = (total_recycled / total_collected * 100.0) if total_collected > 0 else 0.0
    # Approximate lifecycle carbon savings factor (kg CO2e per kg diverted)
    co2_saved = total_recycled * 0.42

    recent = (
        db.query(WasteRecord)
        .order_by(WasteRecord.collection_date.desc(), WasteRecord.id.desc())
        .limit(8)
        .all()
    )

    recent_out = [
        {
            "id": r.id,
            "waste_code": r.waste_code,
            "category": r.category,
            "quantity_kg": round(float(r.quantity_kg), 2),
            "location": r.location,
            "zone": r.zone,
            "collection_date": str(r.collection_date),
            "waste_status": r.waste_status,
            "recycling_status": r.recycling_status,
        }
        for r in recent
    ]

    all_cats = ["Organic", "Plastic", "Paper", "Metal", "Glass", "Electronic", "General Waste"]
    formatted_cats = {c: round(category_totals.get(c, 0.0), 2) for c in all_cats}

    return {
        "total_records": len(records),
        "total_waste_collected_kg": round(total_collected, 2),
        "total_waste_recycled_kg": round(total_recycled, 2),
        "total_pending_waste_kg": round(total_pending, 2),
        "total_disposed_waste_kg": round(total_disposed, 2),
        "recycling_percentage": round(recycling_pct, 2),
        "estimated_co2_saved_kg": round(co2_saved, 2),
        "category_totals": formatted_cats,
        "recent_activities": recent_out,
    }


def compute_dashboard_charts(db: Session) -> Dict[str, Any]:
    records: List[WasteRecord] = db.query(WasteRecord).all()
    categories_meta = {c.name: c for c in db.query(WasteCategory).all()}

    if not records:
        return {
            "daily_collection": [],
            "monthly_generation": [],
            "category_distribution": [],
            "recycling_performance": [],
            "collection_trends": [],
            "zone_comparison": [],
        }

    # Determine latest date in DB so "daily" window always shows meaningful data
    latest_date = max(r.collection_date for r in records)
    daily_start = latest_date - timedelta(days=13)

    daily_map: Dict[str, Dict[str, float]] = defaultdict(lambda: {"collected": 0.0, "recycled": 0.0})
    monthly_map: Dict[str, Dict[str, float]] = defaultdict(lambda: {"collected": 0.0, "recycled": 0.0, "pending": 0.0})
    cat_map: Dict[str, Dict[str, float]] = defaultdict(lambda: {"total": 0.0, "recycled": 0.0, "count": 0})
    zone_map: Dict[str, Dict[str, float]] = defaultdict(lambda: {"total": 0.0, "recycled": 0.0})

    for r in records:
        qty = float(r.quantity_kg or 0.0)
        is_rec = (r.recycling_status or "").strip().lower() in RECYCLED_STATUSES
        is_pend = (r.recycling_status or "").strip().lower() in PENDING_STATUSES

        if r.collection_date >= daily_start:
            dkey = r.collection_date.strftime("%Y-%m-%d")
            daily_map[dkey]["collected"] += qty
            if is_rec:
                daily_map[dkey]["recycled"] += qty

        mkey = r.collection_date.strftime("%Y-%m")
        monthly_map[mkey]["collected"] += qty
        if is_rec:
            monthly_map[mkey]["recycled"] += qty
        elif is_pend:
            monthly_map[mkey]["pending"] += qty

        cat_map[r.category]["total"] += qty
        cat_map[r.category]["count"] += 1
        if is_rec:
            cat_map[r.category]["recycled"] += qty

        zone_map[r.zone]["total"] += qty
        if is_rec:
            zone_map[r.zone]["recycled"] += qty

    daily_collection = [
        {
            "date": d[-5:],
            "full_date": d,
            "collected_kg": round(vals["collected"], 2),
            "recycled_kg": round(vals["recycled"], 2),
        }
        for d, vals in sorted(daily_map.items())
    ]

    monthly_generation = [
        {
            "month": m,
            "collected_kg": round(vals["collected"], 2),
            "recycled_kg": round(vals["recycled"], 2),
            "pending_kg": round(vals["pending"], 2),
            "recycling_rate": round((vals["recycled"] / vals["collected"] * 100.0) if vals["collected"] else 0.0, 2),
        }
        for m, vals in sorted(monthly_map.items())
    ]

    default_colors = {
        "Organic": "#15803d",
        "Plastic": "#0ea5e9",
        "Paper": "#f59e0b",
        "Metal": "#64748b",
        "Glass": "#14b8a6",
        "Electronic": "#8b5cf6",
        "General Waste": "#9ca3af",
    }

    category_distribution = []
    recycling_performance = []
    for cat, vals in sorted(cat_map.items(), key=lambda item: item[1]["total"], reverse=True):
        meta = categories_meta.get(cat)
        color = meta.color_hex if meta else default_colors.get(cat, "#16a34a")
        rate = (vals["recycled"] / vals["total"] * 100.0) if vals["total"] else 0.0
        target = meta.recycling_rate_target if meta else 70.0
        category_distribution.append(
            {
                "category": cat,
                "quantity_kg": round(vals["total"], 2),
                "recycled_kg": round(vals["recycled"], 2),
                "records": int(vals["count"]),
                "color": color,
            }
        )
        recycling_performance.append(
            {
                "category": cat,
                "actual_rate": round(rate, 2),
                "target_rate": round(target, 2),
                "recycled_kg": round(vals["recycled"], 2),
                "total_kg": round(vals["total"], 2),
            }
        )

    zone_comparison = [
        {
            "zone": z,
            "total_kg": round(vals["total"], 2),
            "recycled_kg": round(vals["recycled"], 2),
            "recycling_rate": round((vals["recycled"] / vals["total"] * 100.0) if vals["total"] else 0.0, 2),
        }
        for z, vals in sorted(zone_map.items())
    ]

    return {
        "daily_collection": daily_collection,
        "monthly_generation": monthly_generation,
        "category_distribution": category_distribution,
        "recycling_performance": recycling_performance,
        "collection_trends": monthly_generation,
        "zone_comparison": zone_comparison,
    }
