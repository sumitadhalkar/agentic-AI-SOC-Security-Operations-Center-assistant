"""
File: app/schemas/agent_trace.py
Purpose: Pydantic read model for agent reasoning traces (Explainability
Panel / Agent Logs page).
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class AgentTraceRead(BaseModel):
    id: int
    incident_id: Optional[int] = None
    agent_name: str
    step: str
    reasoning: str
    input_summary: str
    output_summary: str
    tool_calls: list
    confidence_score: float
    duration_ms: int
    created_at: datetime

    model_config = {"from_attributes": True}
