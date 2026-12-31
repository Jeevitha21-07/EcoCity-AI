"""
Waste Categories CRUD API Router:
- GET    /categories              (All authenticated users)
- GET    /categories/{id}         (All authenticated users)
- POST   /categories              (Administrator only)
- PUT    /categories/{id}         (Administrator only)
- DELETE /categories/{id}         (Administrator only)
"""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.security import get_current_user, require_roles
from app.database import get_db
from app.models import User, WasteCategory
from app.schemas.schemas import (
    WasteCategoryCreate,
    WasteCategoryOut,
    WasteCategoryUpdate,
)

router = APIRouter(prefix="/categories", tags=["Waste Categories"])


@router.get(
    "",
    response_model=List[WasteCategoryOut],
    summary="List all waste categories",
    responses={401: {"description": "Authentication required"}},
)
def list_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cats = db.query(WasteCategory).order_by(WasteCategory.id.asc()).all()
    return [WasteCategoryOut.model_validate(c) for c in cats]


@router.get(
    "/{category_id}",
    response_model=WasteCategoryOut,
    summary="Get waste category by ID",
    responses={404: {"description": "Category not found"}},
)
def get_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cat = db.query(WasteCategory).filter(WasteCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Waste category not found.")
    return WasteCategoryOut.model_validate(cat)


@router.post(
    "",
    response_model=WasteCategoryOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create waste category (Admin)",
    responses={
        403: {"description": "Administrator role required"},
        409: {"description": "Category name already exists"},
    },
)
def create_category(
    payload: WasteCategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    clean_name = payload.name.strip()
    existing = db.query(WasteCategory).filter(WasteCategory.name.ilike(clean_name)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Waste category '{clean_name}' already exists.",
        )

    cat = WasteCategory(
        name=clean_name,
        is_recyclable=payload.is_recyclable,
        recycling_rate_target=payload.recycling_rate_target,
        disposal_method=payload.disposal_method.strip(),
        color_hex=payload.color_hex,
        description=(payload.description or "").strip() or None,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return WasteCategoryOut.model_validate(cat)


@router.put(
    "/{category_id}",
    response_model=WasteCategoryOut,
    summary="Update waste category (Admin)",
    responses={
        403: {"description": "Administrator role required"},
        404: {"description": "Category not found"},
        409: {"description": "Duplicate category name"},
    },
)
def update_category(
    category_id: int,
    payload: WasteCategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    cat = db.query(WasteCategory).filter(WasteCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Waste category not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"] is not None:
        clean_name = updates["name"].strip()
        dup = (
            db.query(WasteCategory)
            .filter(WasteCategory.name.ilike(clean_name), WasteCategory.id != category_id)
            .first()
        )
        if dup:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Waste category '{clean_name}' already exists.",
            )
        updates["name"] = clean_name

    for field, value in updates.items():
        if value is not None or field == "description":
            setattr(cat, field, value)

    db.commit()
    db.refresh(cat)
    return WasteCategoryOut.model_validate(cat)


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete waste category (Admin)",
    responses={
        403: {"description": "Administrator role required"},
        404: {"description": "Category not found"},
    },
)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    cat = db.query(WasteCategory).filter(WasteCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Waste category not found.")
    name = cat.name
    db.delete(cat)
    db.commit()
    return {"message": f"Waste category '{name}' deleted successfully.", "id": category_id}
