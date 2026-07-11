"""
File: app/api/v1/endpoints/approvals.py
Purpose: The Human-in-the-Loop gate's API surface. GET lists what's waiting
on a human; POST /decision is the ONLY path in the entire codebase that can
lead to app/integrations/action_dispatcher.py actually executing a
containment action - and only when approve=true.
"""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy.sql import func

from app.auth.deps import get_current_user, require_role
from app.core.exceptions import NotFoundError, SOCPlatformError
from app.database.session import get_db
from app.integrations.action_dispatcher import execute_approved_action
from app.models.approval import Approval, ApprovalStatus
from app.models.incident import Incident, IncidentStatus
from app.models.user import User, UserRole
from app.schemas.approval import ApprovalDecision, ApprovalRead
from app.security.audit import write_audit_log

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("", response_model=list[ApprovalRead])
def list_approvals(
    status: Optional[str] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> list[ApprovalRead]:
    query = db.query(Approval)
    query = query.filter(Approval.status == status) if status else query.filter(Approval.status == ApprovalStatus.PENDING)
    approvals = query.order_by(Approval.created_at.asc()).all()
    return [ApprovalRead.model_validate(a) for a in approvals]


@router.post(
    "/{approval_id}/decision",
    response_model=ApprovalRead,
    dependencies=[Depends(require_role(UserRole.ADMIN, UserRole.ANALYST))],
)
def decide_approval(
    approval_id: int,
    payload: ApprovalDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApprovalRead:
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    if not approval:
        raise NotFoundError(f"Approval {approval_id} not found.")
    if approval.status != ApprovalStatus.PENDING:
        raise SOCPlatformError(f"Approval {approval_id} has already been reviewed.")

    incident = db.query(Incident).filter(Incident.id == approval.incident_id).first()

    approval.status = ApprovalStatus.APPROVED if payload.approve else ApprovalStatus.REJECTED
    approval.review_notes = payload.review_notes
    approval.reviewed_by_user_id = current_user.id
    approval.reviewed_at = func.now()

    action_result_details = {}
    if payload.approve:
        target = (
            incident.alert.entity_host
            or incident.alert.entity_user
            or incident.alert.entity_ip
            or str(incident.id)
        )
        result = execute_approved_action(approval.proposed_action, target, incident.id)
        action_result_details = {"success": result.success, "message": result.message, "used_mock": result.used_mock}
        incident.status = IncidentStatus.APPROVED
    else:
        incident.status = IncidentStatus.REJECTED

    db.commit()
    db.refresh(approval)

    write_audit_log(
        db, actor=current_user.email, actor_type="user", action="approval_decision",
        resource_type="approval", resource_id=approval.id,
        details={"approve": payload.approve, "action": approval.proposed_action, **action_result_details},
    )
    return ApprovalRead.model_validate(approval)
