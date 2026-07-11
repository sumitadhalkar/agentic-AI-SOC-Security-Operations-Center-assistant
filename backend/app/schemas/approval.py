"""
File: app/schemas/approval.py
Purpose: Pydantic models for the Human Approval workflow - the API
contract analysts use to approve/reject agent-proposed actions.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.approval import ApprovalStatus


class ApprovalRead(BaseModel):
    id: int
    incident_id: int
    proposed_action: str
    justification: str
    requested_by_agent: str
    status: ApprovalStatus
    review_notes: str
    reviewed_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ApprovalDecision(BaseModel):
    approve: bool
    review_notes: str = Field(default="", max_length=2000)
