"""
File: app/api/v1/endpoints/audit.py
Purpose: Read-only audit trail API - backs the Audit Logs UI page.
Analyst-and-above only, since this reveals who approved/rejected what.
"""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user, require_role
from app.database.session import get_db
from app.models.audit_log import AuditLog
from app.models.user import User, UserRole
from app.schemas.audit_log import AuditLogRead

router = APIRouter(
    prefix="/audit-logs",
    tags=["audit"],
    dependencies=[Depends(require_role(UserRole.ADMIN, UserRole.ANALYST))],
)


@router.get("", response_model=list[AuditLogRead])
def list_audit_logs(
    resource_type: Optional[str] = None,
    actor: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AuditLogRead]:
    query = db.query(AuditLog)
    if resource_type:
        query = query.filter(AuditLog.resource_type == resource_type)
    if actor:
        query = query.filter(AuditLog.actor == actor)
    logs = query.order_by(AuditLog.created_at.desc()).limit(500).all()
    return [AuditLogRead.model_validate(log) for log in logs]
