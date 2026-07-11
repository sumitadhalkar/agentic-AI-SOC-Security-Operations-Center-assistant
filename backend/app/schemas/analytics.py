"""
File: app/schemas/analytics.py
Purpose: Pydantic response model for the Analytics Dashboard summary API.
"""
from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    total_alerts: int
    total_incidents: int
    false_positive_rate: float
    avg_risk_score: float
    pending_approvals: int
    alerts_by_severity: dict
    incidents_by_status: dict
    incidents_by_threat_category: dict
