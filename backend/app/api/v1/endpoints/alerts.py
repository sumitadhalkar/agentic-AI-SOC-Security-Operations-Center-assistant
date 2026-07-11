"""
File: app/api/v1/endpoints/alerts.py
Purpose: Alert ingestion and listing API. `ingest_alert` is the single
integration point where a raw alert becomes a fully investigated Incident:
it persists the alert, runs the full LangGraph agent pipeline synchronously,
then persists the resulting Incident, AgentTrace rows, and (if the
Governance Agent requires it) a pending Approval row.

Note: pipeline execution is synchronous for demo simplicity. At real SOC
alert volume (200+/day) this would move to a background task queue
(Celery/RQ) - documented here rather than built, since TechCorp's current
volume does not require it yet.
"""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.graph import run_pipeline
from app.agents.state import SOCState
from app.auth.deps import get_current_user, require_role
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.evaluation.evaluator import evaluate_pipeline_run
from app.integrations import defender_adapter, sentinel_adapter, splunk_adapter
from app.models.agent_trace import AgentTrace
from app.models.alert import Alert, AlertStatus
from app.models.approval import Approval
from app.models.incident import Incident, IncidentStatus
from app.models.user import User, UserRole
from app.rag.knowledge_graph import get_knowledge_graph
from app.schemas.alert import AlertIngest, AlertRead
from app.schemas.incident import IncidentRead
from app.security.audit import write_audit_log

router = APIRouter(prefix="/alerts", tags=["alerts"])

_SOURCE_ADAPTERS = {
    "microsoft_sentinel": sentinel_adapter,
    "splunk": splunk_adapter,
    "microsoft_defender": defender_adapter,
}


def _persist_pipeline_result(db: Session, alert: Alert, final_state: SOCState) -> Incident:
    triage = final_state.get("triage", {})
    threat_intel = final_state.get("threat_intel", {})
    risk = final_state.get("risk", {})
    proposed_action = final_state.get("proposed_action", {})
    governance = final_state.get("governance", {})
    is_false_positive = bool(final_state.get("is_false_positive"))
    requires_approval = bool(governance.get("requires_human_approval"))

    alert.status = (
        AlertStatus.DISMISSED_FALSE_POSITIVE if is_false_positive
        else AlertStatus.PENDING_APPROVAL if requires_approval
        else AlertStatus.TRIAGED
    )
    db.add(alert)

    incident_status = (
        IncidentStatus.CLOSED if is_false_positive
        else IncidentStatus.PENDING_APPROVAL if requires_approval
        else IncidentStatus.APPROVED
    )

    incident = Incident(
        alert_id=alert.id,
        title=alert.title,
        threat_category=triage.get("threat_category", "uncategorized"),
        summary=final_state.get("report", ""),
        risk_score=risk.get("risk_score", 0.0),
        confidence_score=risk.get("confidence", triage.get("confidence", 0.0)),
        mitre_techniques=threat_intel.get("mitre_techniques", []),
        threat_intel=threat_intel,
        recommended_response=proposed_action.get("proposed_action", ""),
        status=incident_status,
    )
    db.add(incident)
    db.flush()  # populate incident.id for FK references below

    for trace in final_state.get("traces", []):
        db.add(AgentTrace(incident_id=incident.id, **trace))

    if not is_false_positive and requires_approval:
        db.add(
            Approval(
                incident_id=incident.id,
                proposed_action=proposed_action.get("proposed_action", "escalate_to_analyst"),
                justification=proposed_action.get("justification", ""),
                requested_by_agent="incident_response_agent",
            )
        )

    technique_ids = [t["id"] for t in threat_intel.get("mitre_techniques", [])]
    if technique_ids:
        get_knowledge_graph().add_incident_techniques(incident.id, technique_ids)

    db.commit()
    db.refresh(incident)
    return incident


@router.post("/ingest", response_model=IncidentRead)
def ingest_alert(
    payload: AlertIngest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> IncidentRead:
    alert = Alert(**payload.model_dump())
    db.add(alert)
    db.commit()
    db.refresh(alert)

    alert_context = AlertRead.model_validate(alert).model_dump(mode="json")
    final_state = run_pipeline(alert_context)
    evaluation = evaluate_pipeline_run(final_state)

    incident = _persist_pipeline_result(db, alert, final_state)

    write_audit_log(
        db, actor=current_user.email, actor_type="user", action="ingest_alert",
        resource_type="alert", resource_id=alert.id, details={"evaluation": evaluation},
    )
    return IncidentRead.model_validate(incident)


@router.post(
    "/sync/{source}",
    response_model=list[IncidentRead],
    dependencies=[Depends(require_role(UserRole.ADMIN, UserRole.ANALYST))],
)
def sync_alerts_from_source(
    source: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> list[IncidentRead]:
    adapter = _SOURCE_ADAPTERS.get(source)
    if adapter is None:
        raise NotFoundError(f"Unknown alert source '{source}'. Available: {list(_SOURCE_ADAPTERS)}")

    incidents = []
    for raw_alert in adapter.fetch_alerts():
        if db.query(Alert).filter(Alert.external_id == raw_alert["external_id"]).first():
            continue  # already ingested - fetch_alerts fixtures are stable across syncs

        alert = Alert(**raw_alert)
        db.add(alert)
        db.commit()
        db.refresh(alert)

        alert_context = AlertRead.model_validate(alert).model_dump(mode="json")
        final_state = run_pipeline(alert_context)
        incidents.append(_persist_pipeline_result(db, alert, final_state))

    write_audit_log(
        db, actor=current_user.email, actor_type="user", action="sync_alerts",
        resource_type="source", resource_id=source, details={"ingested_count": len(incidents)},
    )
    return [IncidentRead.model_validate(i) for i in incidents]


@router.get("", response_model=list[AlertRead])
def list_alerts(
    status: Optional[str] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> list[AlertRead]:
    query = db.query(Alert)
    if status:
        query = query.filter(Alert.status == status)
    alerts = query.order_by(Alert.created_at.desc()).limit(200).all()
    return [AlertRead.model_validate(a) for a in alerts]


@router.get("/{alert_id}", response_model=AlertRead)
def get_alert(
    alert_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> AlertRead:
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise NotFoundError(f"Alert {alert_id} not found.")
    return AlertRead.model_validate(alert)
