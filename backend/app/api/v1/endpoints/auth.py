"""
File: app/api/v1/endpoints/auth.py
Purpose: Local JWT auth endpoints (login, current user). User creation is
restricted to admins via the users endpoint, not open self-registration -
this is an internal SOC tool, not a public app.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.auth.jwt_handler import create_access_token
from app.auth.password import verify_password
from app.core.exceptions import AuthenticationError
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import LoginRequest, Token, UserRead
from app.security.audit import write_audit_log

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> Token:
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise AuthenticationError("Incorrect email or password.")
    if not user.is_active:
        raise AuthenticationError("This account has been deactivated.")

    access_token = create_access_token(subject=user.email, role=user.role.value)
    write_audit_log(
        db, actor=user.email, actor_type="user", action="login",
        resource_type="user", resource_id=user.id,
    )
    return Token(access_token=access_token, user=UserRead.model_validate(user))


@router.get("/me", response_model=UserRead)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(current_user)
