"""
File: app/api/v1/endpoints/analytics.py
Purpose: Aggregate metrics API - backs the Analytics Dashboard, including
TechCorp's headline KPI: false-positive rate before vs. after AI triage.
"""
from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.database.session import get_db
from app.models.alert import Alert, AlertStatus
from app.models.approval import Approval, ApprovalStatus
from app.models.incident import Incident
from app.models.user import User
from app.schemas.analytics import AnalyticsSummary

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
def get_analytics_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> AnalyticsSummary:
    total_alerts = db.query(func.count(Alert.id)).scalar() or 0
    total_incidents = db.query(func.count(Incident.id)).scalar() or 0
    dismissed_count = (
        db.query(func.count(Alert.id)).filter(Alert.status == AlertStatus.DISMISSED_FALSE_POSITIVE).scalar() or 0
    )
    avg_risk_score = db.query(func.avg(Incident.risk_score)).scalar() or 0.0
    pending_approvals = (
        db.query(func.count(Approval.id)).filter(Approval.status == ApprovalStatus.PENDING).scalar() or 0
    )

    severity_counts = Counter(row[0].value for row in db.query(Alert.severity).all())
    status_counts = Counter(row[0].value for row in db.query(Incident.status).all())
    category_counts = Counter(row[0] for row in db.query(Incident.threat_category).all() if row[0])

    return AnalyticsSummary(
        total_alerts=total_alerts,
        total_incidents=total_incidents,
        false_positive_rate=round(dismissed_count / total_alerts, 3) if total_alerts else 0.0,
        avg_risk_score=round(float(avg_risk_score), 1),
        pending_approvals=pending_approvals,
        alerts_by_severity=dict(severity_counts),
        incidents_by_status=dict(status_counts),
        incidents_by_threat_category=dict(category_counts),
    )
