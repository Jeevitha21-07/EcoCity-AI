"""
Users & Role Management API Router:
- GET    /users        (Administrator only)
- PUT    /users/{id}   (Self for profile info; Administrator for role/is_active)
- DELETE /users/{id}   (Administrator only)
"""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.security import get_current_user, hash_password, require_roles
from app.database import get_db
from app.models import User
from app.schemas.schemas import AdminUserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["Users & RBAC"])


@router.post(
    "",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create user account (Admin)",
    responses={
        403: {"description": "Administrator role required"},
        409: {"description": "Email already exists"},
    },
)
def create_user(
    payload: AdminUserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )
    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        department=(payload.department or "Municipal Operations").strip(),
        is_active=payload.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get(
    "",
    response_model=List[UserOut],
    summary="List all users (Admin)",
    responses={403: {"description": "Administrator role required"}},
)
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    users = db.query(User).order_by(User.id.asc()).all()
    return [UserOut.model_validate(u) for u in users]


@router.get(
    "/{user_id}",
    response_model=UserOut,
    summary="Get user by ID (Admin or self)",
    responses={
        403: {"description": "Access denied"},
        404: {"description": "User not found"},
    },
)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "Administrator" and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an Administrator can inspect other users' profiles.",
        )
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return UserOut.model_validate(target)


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    is_admin = current_user.role == "Administrator"
    is_self = current_user.id == user_id

    if not is_admin and not is_self:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an Administrator can modify other users' accounts.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if not is_admin and ("role" in updates or "is_active" in updates):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an Administrator can change roles or account activation status.",
        )

    for field, value in updates.items():
        if value is not None:
            setattr(target, field, value)

    db.commit()
    db.refresh(target)
    return UserOut.model_validate(target)


@router.delete("/{user_id}", status_code=status.HTTP_200_OK)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot delete their own active account.",
        )
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    email = target.email
    db.delete(target)
    db.commit()
    return {"message": f"User '{email}' deleted successfully.", "id": user_id}
