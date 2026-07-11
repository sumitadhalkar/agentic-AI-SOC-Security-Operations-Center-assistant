"""
File: app/auth/deps.py
Purpose: FastAPI dependencies for authentication and RBAC authorization.
Every protected endpoint depends on `get_current_user`; endpoints that
require elevated privileges additionally depend on `require_role(...)`.
"""
from typing import Iterable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth.jwt_handler import decode_access_token
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.database.session import get_db
from app.models.user import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login", auto_error=False)


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    if not token:
        raise AuthenticationError("Not authenticated.")

    payload = decode_access_token(token)
    if not payload:
        raise AuthenticationError("Invalid or expired token.")

    user = db.query(User).filter(User.email == payload.get("sub")).first()
    if not user or not user.is_active:
        raise AuthenticationError("User not found or inactive.")

    return user


def require_role(*allowed_roles: Iterable[UserRole]):
    """Returns a dependency that only lets through the given roles."""

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise AuthorizationError(
                f"Role '{current_user.role.value}' is not permitted to perform this action."
            )
        return current_user

    return _dependency
