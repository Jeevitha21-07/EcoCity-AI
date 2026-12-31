"""
Dashboard Analytics API Router:
- GET /dashboard/stats
- GET /dashboard/charts
"""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.security import get_current_user
from app.database import get_db
from app.models import User, WasteCategory
from app.schemas.schemas import WasteCategoryOut
from app.services.analytics_service import compute_dashboard_charts, compute_dashboard_stats

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats")
def dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return compute_dashboard_stats(db)


@router.get("/charts")
def dashboard_charts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return compute_dashboard_charts(db)


@router.get("/categories", response_model=List[WasteCategoryOut])
def dashboard_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cats = db.query(WasteCategory).order_by(WasteCategory.id.asc()).all()
    return [WasteCategoryOut.model_validate(c) for c in cats]
