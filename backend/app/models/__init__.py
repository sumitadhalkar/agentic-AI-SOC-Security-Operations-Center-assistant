"""
File: app/models/__init__.py
Purpose: Import every model so Base.metadata knows about all tables before
init_db.create_all() runs.
"""
from app.models.agent_trace import AgentTrace
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.approval import Approval, ApprovalStatus
from app.models.audit_log import AuditLog
from app.models.incident import Incident, IncidentStatus
from app.models.user import User, UserRole

__all__ = [
    "AgentTrace",
    "Alert",
    "AlertSeverity",
    "AlertStatus",
    "Approval",
    "ApprovalStatus",
    "AuditLog",
    "Incident",
    "IncidentStatus",
    "User",
    "UserRole",
]
