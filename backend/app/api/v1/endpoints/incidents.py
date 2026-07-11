"""
File: app/api/v1/endpoints/incidents.py
Purpose: Incident detail/list API - backs the Alert Queue, Incident Detail,
Investigation, and Explainability Panel UI pages.
"""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.models.agent_trace import AgentTrace
from app.models.incident import Incident
from app.models.user import User
from app.rag.knowledge_graph import get_knowledge_graph
from app.schemas.agent_trace import AgentTraceRead
from app.schemas.incident import IncidentRead, IncidentSummary

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentSummary])
def list_incidents(
    status: Optional[str] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> list[IncidentSummary]:
    query = db.query(Incident)
    if status:
        query = query.filter(Incident.status == status)
    incidents = query.order_by(Incident.risk_score.desc(), Incident.created_at.desc()).limit(200).all()
    return [IncidentSummary.model_validate(i) for i in incidents]


@router.get("/{incident_id}", response_model=IncidentRead)
def get_incident(
    incident_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> IncidentRead:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise NotFoundError(f"Incident {incident_id} not found.")
    return IncidentRead.model_validate(incident)


@router.get("/{incident_id}/traces", response_model=list[AgentTraceRead])
def get_incident_traces(
    incident_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> list[AgentTraceRead]:
    traces = (
        db.query(AgentTrace)
        .filter(AgentTrace.incident_id == incident_id)
        .order_by(AgentTrace.created_at.asc())
        .all()
    )
    return [AgentTraceRead.model_validate(t) for t in traces]


@router.get("/{incident_id}/mitre-graph")
def get_incident_mitre_graph(
    incident_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> dict:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise NotFoundError(f"Incident {incident_id} not found.")

    graph = get_knowledge_graph()
    nodes, edges_seen = [], set()
    for technique in incident.mitre_techniques:
        technique_id = technique["id"]
        nodes.append({"id": f"technique:{technique_id}", "label": technique["name"], "type": "technique"})
        for related in graph.get_related(f"technique:{technique_id}"):
            edge_key = tuple(sorted([f"technique:{technique_id}", related["id"]]))
            if edge_key not in edges_seen:
                edges_seen.add(edge_key)
                nodes.append({"id": related["id"], "label": related["label"], "type": related["id"].split(":")[0]})

    edges = [{"source": a, "target": b} for a, b in edges_seen]
    return {"incident_id": incident_id, "nodes": nodes, "edges": edges}
