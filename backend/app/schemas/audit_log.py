"""
File: app/schemas/audit_log.py
Purpose: Pydantic read model for the audit trail API/page.
"""
from datetime import datetime

from pydantic import BaseModel


class AuditLogRead(BaseModel):
    id: int
    actor: str
    actor_type: str
    action: str
    resource_type: str
    resource_id: str
    details: dict
    created_at: datetime

    model_config = {"from_attributes": True}
