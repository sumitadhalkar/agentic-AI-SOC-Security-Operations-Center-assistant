"""
File: app/agents/graph.py
Purpose: Wires every agent into a single LangGraph StateGraph - the actual
multi-agent orchestration. Control flow is explicit (conditional edges),
not left to an LLM to improvise, which is what makes the pipeline
auditable: every possible path through the SOC pipeline is enumerable.

Graph shape:
  planning -> triage -> [false positive? -> report_generation : investigation]
  investigation -> threat_intel -> risk_scoring -> reflection
  reflection -> [needs_reinvestigation? -> investigation : incident_response]
  incident_response -> governance -> report_generation -> END
"""
from functools import lru_cache

from langgraph.graph import END, StateGraph

from app.agents import (
    governance_agent,
    incident_response_agent,
    investigation_agent,
    planning_agent,
    reflection_agent,
    report_generation_agent,
    risk_scoring_agent,
    threat_intel_agent,
    triage_agent,
)
from app.agents.state import SOCState


def _route_after_triage(state: SOCState) -> str:
    return "report_generation" if state.get("is_false_positive") else "investigation"


def _route_after_reflection(state: SOCState) -> str:
    if state.get("reflection", {}).get("needs_reinvestigation"):
        return "investigation"
    return "incident_response"


def build_soc_graph():
    graph = StateGraph(SOCState)

    graph.add_node("planning", planning_agent.run)
    graph.add_node("triage", triage_agent.run)
    graph.add_node("investigation", investigation_agent.run)
    graph.add_node("threat_intel", threat_intel_agent.run)
    graph.add_node("risk_scoring", risk_scoring_agent.run)
    graph.add_node("reflection", reflection_agent.run)
    graph.add_node("incident_response", incident_response_agent.run)
    graph.add_node("governance", governance_agent.run)
    graph.add_node("report_generation", report_generation_agent.run)

    graph.set_entry_point("planning")
    graph.add_edge("planning", "triage")
    graph.add_conditional_edges(
        "triage",
        _route_after_triage,
        {"report_generation": "report_generation", "investigation": "investigation"},
    )
    graph.add_edge("investigation", "threat_intel")
    graph.add_edge("threat_intel", "risk_scoring")
    graph.add_edge("risk_scoring", "reflection")
    graph.add_conditional_edges(
        "reflection",
        _route_after_reflection,
        {"investigation": "investigation", "incident_response": "incident_response"},
    )
    graph.add_edge("incident_response", "governance")
    graph.add_edge("governance", "report_generation")
    graph.add_edge("report_generation", END)

    return graph.compile()


@lru_cache
def get_soc_graph():
    return build_soc_graph()


def run_pipeline(alert: dict) -> SOCState:
    """Entry point used by the alert ingestion API service."""
    graph = get_soc_graph()
    initial_state: SOCState = {"alert": alert, "traces": [], "reinvestigation_count": 0}
    final_state: SOCState = graph.invoke(initial_state)
    return final_state
