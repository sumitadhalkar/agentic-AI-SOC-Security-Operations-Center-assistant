"""
File: app/api/v1/endpoints/agents.py
Purpose: Cross-incident agent trace feed - backs the Agent Logs UI page,
where an analyst can watch every agent's reasoning across the whole SOC,
not just within a single incident (see incidents.py for the per-incident view).
"""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.database.session import get_db
from app.models.agent_trace import AgentTrace
from app.models.user import User
from app.schemas.agent_trace import AgentTraceRead

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("/traces", response_model=list[AgentTraceRead])
def list_agent_traces(
    agent_name: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AgentTraceRead]:
    query = db.query(AgentTrace)
    if agent_name:
        query = query.filter(AgentTrace.agent_name == agent_name)
    traces = query.order_by(AgentTrace.created_at.desc()).limit(300).all()
    return [AgentTraceRead.model_validate(t) for t in traces]
