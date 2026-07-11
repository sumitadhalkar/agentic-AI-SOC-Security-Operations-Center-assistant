"""
File: app/api/v1/endpoints/users.py
Purpose: User management API (admin-only) - the User Management UI page's
backend. Also exposes the current user's effective permission set for the
frontend to conditionally render admin-only controls.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user, require_role
from app.auth.password import hash_password
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserRead
from app.security.audit import write_audit_log
from app.security.rbac import permissions_for_role

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserRead], dependencies=[Depends(require_role(UserRole.ADMIN))])
def list_users(db: Session = Depends(get_db)) -> list[UserRead]:
    return [UserRead.model_validate(u) for u in db.query(User).order_by(User.created_at.desc()).all()]


@router.post("", response_model=UserRead, dependencies=[Depends(require_role(UserRole.ADMIN))])
def create_user(payload: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> UserRead:
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    write_audit_log(
        db, actor=current_user.email, actor_type="user", action="create_user",
        resource_type="user", resource_id=user.id, details={"created_role": user.role.value},
    )
    return UserRead.model_validate(user)


@router.patch("/{user_id}/deactivate", response_model=UserRead, dependencies=[Depends(require_role(UserRole.ADMIN))])
def deactivate_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> UserRead:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundError(f"User {user_id} not found.")
    user.is_active = False
    db.commit()
    db.refresh(user)
    write_audit_log(
        db, actor=current_user.email, actor_type="user", action="deactivate_user",
        resource_type="user", resource_id=user.id,
    )
    return UserRead.model_validate(user)


@router.get("/me/permissions")
def read_my_permissions(current_user: User = Depends(get_current_user)) -> dict:
    return {"role": current_user.role.value, "permissions": permissions_for_role(current_user.role)}
