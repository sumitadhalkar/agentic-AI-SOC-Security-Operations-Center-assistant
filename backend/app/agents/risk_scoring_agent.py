"""
File: app/agents/risk_scoring_agent.py
Purpose: Risk Scoring Agent - combines triage, investigation, and threat
intel findings into a single 0-100 risk score used to prioritize the
Alert Queue and decide urgency of human review.

Responsibilities: composite risk scoring.
Inputs: state["triage"], state["investigation"], state["threat_intel"].
Outputs: state["risk"] = {risk_score, factors, confidence, reasoning}.
Failure handling: clamps the score to [0, 100] regardless of what the LLM
returns, since a hallucinated score must never propagate to the dashboard.
"""
from app.agents.base import append_trace, step_timer, system_prompt_with_defense
from app.agents.state import SOCState
from app.llm.factory import get_llm_client
from app.security.output_validation import clamp_confidence, clamp_score

AGENT_NAME = "risk_scoring_agent"

_SYSTEM_PROMPT = system_prompt_with_defense(
    "You are the Risk Scoring Agent for a SOC. Given triage, investigation, and threat "
    "intelligence findings (as JSON context below), produce a 0-100 risk_score reflecting "
    "likely business impact and urgency, with contributing factors."
)


def run(state: SOCState) -> SOCState:
    triage = state.get("triage", {})
    investigation = state.get("investigation", {})
    threat_intel = state.get("threat_intel", {})
    llm = get_llm_client()

    prompt = (
        f"TRIAGE: {triage}\nINVESTIGATION: {investigation}\nTHREAT_INTEL: {threat_intel}"
    )

    with step_timer() as timing:
        result = llm.generate_structured(_SYSTEM_PROMPT, prompt, task="risk_scoring")

    result["risk_score"] = clamp_score(result.get("risk_score", 0), 0.0, 100.0)
    result["confidence"] = clamp_confidence(result.get("confidence", 0.5))
    state["risk"] = result

    append_trace(
        state,
        agent_name=AGENT_NAME,
        step="risk_scoring",
        reasoning=result.get("reasoning", ""),
        input_summary=f"threat_category={triage.get('threat_category', 'unknown')}",
        output_summary=str(result),
        confidence=result["confidence"],
        duration_ms=timing["ms"],
    )
    return state
