"""
File: app/schemas/incident.py
Purpose: Pydantic models for incidents - the enriched, agent-produced view
of an alert (MITRE mapping, threat intel, risk score, recommended response).
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.incident import IncidentStatus


class IncidentRead(BaseModel):
    id: int
    alert_id: int
    title: str
    threat_category: str
    summary: str
    risk_score: float
    confidence_score: float
    mitre_techniques: list
    threat_intel: dict
    recommended_response: str
    status: IncidentStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class IncidentSummary(BaseModel):
    """Lightweight shape for list views (Alert Queue / Dashboard)."""

    id: int
    alert_id: int
    title: str
    threat_category: str
    risk_score: float
    status: IncidentStatus
    created_at: datetime

    model_config = {"from_attributes": True}
