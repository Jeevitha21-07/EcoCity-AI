"""
Waste Management CRUD API Router:
- POST   /waste
- GET    /waste         (search, category/status filters, pagination)
- GET    /waste/{id}
- PUT    /waste/{id}
- DELETE /waste/{id}    (Administrator & Waste Management Officer)
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth.security import get_current_user, require_roles
from app.database import get_db
from app.models import RecyclingRecord, User, WasteRecord
from app.schemas.schemas import (
    WasteListResponse,
    WasteRecordCreate,
    WasteRecordOut,
    WasteRecordUpdate,
)

router = APIRouter(prefix="/waste", tags=["Waste Management"])


def _generate_waste_code() -> str:
    return f"WST-{datetime.utcnow().strftime('%y%m')}-{uuid4().hex[:6].upper()}"


@router.post("", response_model=WasteRecordOut, status_code=status.HTTP_201_CREATED)
def create_waste_record(
    payload: WasteRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("Administrator", "Waste Management Officer", "Recycling Center Manager")
    ),
):
    waste_code = (payload.waste_code or "").strip() or _generate_waste_code()
    if db.query(WasteRecord).filter(WasteRecord.waste_code == waste_code).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Waste code '{waste_code}' already exists.",
        )

    record = WasteRecord(
        waste_code=waste_code,
        category=payload.category,
        quantity_kg=payload.quantity_kg,
        location=payload.location.strip(),
        zone=payload.zone.strip(),
        location_type=payload.location_type.strip(),
        collection_date=payload.collection_date,
        waste_status=payload.waste_status,
        recycling_status=payload.recycling_status,
        moisture_pct=payload.moisture_pct,
        density_kg_m3=payload.density_kg_m3,
        contamination_pct=payload.contamination_pct,
        calorific_value_mj=payload.calorific_value_mj,
        recyclable_potential_score=payload.recyclable_potential_score,
        unit_weight_kg=payload.unit_weight_kg,
        notes=payload.notes,
        created_by=current_user.id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return WasteRecordOut.model_validate(record)


@router.get("", response_model=WasteListResponse)
def list_waste_records(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    waste_status: Optional[str] = Query(default=None),
    recycling_status: Optional[str] = Query(default=None),
    zone: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(WasteRecord)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                WasteRecord.waste_code.ilike(term),
                WasteRecord.location.ilike(term),
                WasteRecord.category.ilike(term),
                WasteRecord.zone.ilike(term),
                WasteRecord.notes.ilike(term),
            )
        )
    if category and category != "All":
        query = query.filter(WasteRecord.category == category)
    if waste_status and waste_status != "All":
        query = query.filter(WasteRecord.waste_status == waste_status)
    if recycling_status and recycling_status != "All":
        query = query.filter(WasteRecord.recycling_status == recycling_status)
    if zone and zone != "All":
        query = query.filter(WasteRecord.zone == zone)

    total = query.count()
    items = (
        query.order_by(WasteRecord.collection_date.desc(), WasteRecord.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return WasteListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[WasteRecordOut.model_validate(i) for i in items],
    )


@router.get("/{record_id}", response_model=WasteRecordOut)
def get_waste_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = db.query(WasteRecord).filter(WasteRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Waste record not found.")
    return WasteRecordOut.model_validate(rec)


@router.put("/{record_id}", response_model=WasteRecordOut)
def update_waste_record(
    record_id: int,
    payload: WasteRecordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = db.query(WasteRecord).filter(WasteRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Waste record not found.")

    updates = payload.model_dump(exclude_unset=True)

    # Recycling Center Manager may only update recycling/waste processing statuses & notes
    if current_user.role == "Recycling Center Manager":
        allowed = {"recycling_status", "waste_status", "notes", "contamination_pct"}
        disallowed = set(updates.keys()) - allowed
        if disallowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Recycling Center Manager can only update: {', '.join(sorted(allowed))}.",
            )

    prev_recycling_status = rec.recycling_status
    for field, value in updates.items():
        setattr(rec, field, value)

    # Automatically log a RecyclingRecord when marked Recycled/Composted
    if (
        rec.recycling_status in ("Recycled", "Composted")
        and prev_recycling_status != rec.recycling_status
    ):
        yield_rate = 0.85 if rec.recycling_status == "Recycled" else 0.78
        db.add(
            RecyclingRecord(
                waste_record_id=rec.id,
                facility_name="EcoCity Central MRF" if rec.recycling_status == "Recycled" else "GreenBio Compost Plant",
                processed_quantity_kg=rec.quantity_kg,
                recovered_quantity_kg=round(rec.quantity_kg * yield_rate, 2),
                method="Sorted Mechanical Recycling" if rec.recycling_status == "Recycled" else "Aerobic Composting",
                verified_by=current_user.full_name,
            )
        )

    db.commit()
    db.refresh(rec)
    return WasteRecordOut.model_validate(rec)


@router.delete("/{record_id}", status_code=status.HTTP_200_OK)
def delete_waste_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator", "Waste Management Officer")),
):
    rec = db.query(WasteRecord).filter(WasteRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Waste record not found.")

    waste_code = rec.waste_code
    db.delete(rec)
    db.commit()
    return {"message": f"Waste record '{waste_code}' deleted successfully.", "id": record_id}
