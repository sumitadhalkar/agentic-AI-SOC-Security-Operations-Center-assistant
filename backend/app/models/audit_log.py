"""
File: app/models/audit_log.py
Purpose: Immutable audit trail for every security-relevant action taken by a
human or an agent - API access, approvals, agent tool calls, config changes.
"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str] = mapped_column(String(255), nullable=False)  # user email or agent name
    actor_type: Mapped[str] = mapped_column(String(20), default="user")  # "user" | "agent" | "system"
    action: Mapped[str] = mapped_column(String(255), nullable=False)  # "approve_action", "login", "tool_call"
    resource_type: Mapped[str] = mapped_column(String(100), default="")  # "incident", "alert", "approval"
    resource_id: Mapped[str] = mapped_column(String(100), default="")
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
