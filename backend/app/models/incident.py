"""
File: app/models/incident.py
Purpose: An Incident is what the Triage Agent creates once an alert is judged
worth investigating. It accumulates the investigation, threat intel, MITRE
mapping and risk score produced by the agent pipeline.
"""
import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.base import Base


class IncidentStatus(str, enum.Enum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    CLOSED = "closed"


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(primary_key=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    threat_category: Mapped[str] = mapped_column(String(100), default="")  # phishing, malware, etc.
    summary: Mapped[str] = mapped_column(Text, default="")
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-1
    mitre_techniques: Mapped[list] = mapped_column(JSON, default=list)  # [{"id": "T1566", "name": "Phishing"}]
    threat_intel: Mapped[dict] = mapped_column(JSON, default=dict)
    recommended_response: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[IncidentStatus] = mapped_column(Enum(IncidentStatus), default=IncidentStatus.OPEN)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    alert = relationship("Alert", back_populates="incidents")
    approvals = relationship("Approval", back_populates="incident", cascade="all, delete-orphan")
    agent_traces = relationship("AgentTrace", back_populates="incident", cascade="all, delete-orphan")
