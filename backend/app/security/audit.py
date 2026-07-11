"""
File: app/security/audit.py
Purpose: Single helper every endpoint calls to write an audit log row,
so the audit trail format stays consistent across the whole API surface.
"""
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def write_audit_log(
    db: Session,
    *,
    actor: str,
    actor_type: str,
    action: str,
    resource_type: str = "",
    resource_id: str = "",
    details: dict | None = None,
) -> None:
    entry = AuditLog(
        actor=actor,
        actor_type=actor_type,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details=details or {},
    )
    db.add(entry)
    db.commit()
