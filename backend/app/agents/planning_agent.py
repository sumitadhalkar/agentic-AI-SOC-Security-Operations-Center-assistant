"""
File: app/agents/planning_agent.py
Purpose: Planning Agent - the first node in the pipeline. Decides which
investigation tools are worth calling for this specific alert (no point
querying VirusTotal for an IP that doesn't exist in the alert) before any
LLM reasoning happens, keeping tool calls purposeful rather than blanket.

Responsibilities: build an investigation plan.
Inputs: raw alert dict.
Outputs: state["plan"] = {call_ip_reputation, call_mitre_mapping, ...}.
Tools: none (pure rule-based planning over structured alert fields).
Memory: none (stateless per-alert).
Failure handling: never fails - defaults to "investigate everything available".
"""
from app.agents.base import append_trace, step_timer
from app.agents.state import SOCState

AGENT_NAME = "planning_agent"


def run(state: SOCState) -> SOCState:
    alert = state["alert"]

    with step_timer() as timing:
        plan = {
            "call_ip_reputation": bool(alert.get("entity_ip")),
            "call_mitre_mapping": True,
            "call_threat_intel_rag": True,
            "investigate_user_entity": bool(alert.get("entity_user")),
            "investigate_host_entity": bool(alert.get("entity_host")),
        }

    reasoning = (
        f"Alert has entity_ip={'yes' if alert.get('entity_ip') else 'no'}, "
        f"entity_user={'yes' if alert.get('entity_user') else 'no'}, "
        f"entity_host={'yes' if alert.get('entity_host') else 'no'} - "
        "planned investigation steps accordingly."
    )

    state["plan"] = plan
    append_trace(
        state,
        agent_name=AGENT_NAME,
        step="planning",
        reasoning=reasoning,
        input_summary=f"alert_title={alert.get('title', '')[:200]}",
        output_summary=str(plan),
        confidence=1.0,
        duration_ms=timing["ms"],
    )
    return state
