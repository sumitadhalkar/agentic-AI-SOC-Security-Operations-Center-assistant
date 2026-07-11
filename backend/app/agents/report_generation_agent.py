"""
File: app/agents/report_generation_agent.py
Purpose: Report Generation Agent - the final node. Turns the accumulated,
structured findings from every prior agent into a single human-readable
incident summary for the analyst reviewing the Human Approval screen.

Responsibilities: narrative synthesis of the full investigation.
Inputs: the full SOCState.
Outputs: state["report"] (free text).
"""
from app.agents.base import append_trace, step_timer, system_prompt_with_defense
from app.agents.state import SOCState
from app.llm.factory import get_llm_client

AGENT_NAME = "report_generation_agent"

_SYSTEM_PROMPT = system_prompt_with_defense(
    "You are the Report Generation Agent for a SOC. Write a concise (4-6 sentence) incident "
    "summary for a human analyst, covering: what happened, why it matters, the risk level, "
    "and the recommended action awaiting their approval. Plain prose, no JSON."
)


def run(state: SOCState) -> SOCState:
    alert = state.get("alert", {})
    triage = state.get("triage", {})
    threat_intel = state.get("threat_intel", {})
    risk = state.get("risk", {})
    proposed_action = state.get("proposed_action", {})
    llm = get_llm_client()

    prompt = (
        f"ALERT_TITLE: {alert.get('title', '')}\n"
        f"TRIAGE: {triage}\nTHREAT_INTEL: {threat_intel}\nRISK: {risk}\n"
        f"PROPOSED_ACTION: {proposed_action}"
    )

    with step_timer() as timing:
        report_text = llm.generate_text(_SYSTEM_PROMPT, prompt, temperature=0.3)

    state["report"] = report_text

    append_trace(
        state,
        agent_name=AGENT_NAME,
        step="report_generation",
        reasoning="Synthesized final narrative summary from full pipeline state.",
        input_summary=alert.get("title", "")[:200],
        output_summary=report_text[:500],
        confidence=risk.get("confidence", 0.5),
        duration_ms=timing["ms"],
    )
    return state
