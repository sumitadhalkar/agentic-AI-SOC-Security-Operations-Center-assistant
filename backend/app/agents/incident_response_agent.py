"""
File: app/agents/incident_response_agent.py
Purpose: Incident Response Agent - proposes the containment/response action
for a confirmed incident. It PROPOSES only; it never calls an integration
adapter directly. The proposal becomes a pending Approval row (created by
the API service layer) and only the Governance Agent's sign-off plus a
human analyst's approval lets app/integrations/action_dispatcher.py execute it.

Responsibilities: propose a response action from the standard playbook.
Inputs: state["triage"], state["threat_intel"], state["risk"].
Outputs: state["proposed_action"] = {action, justification, confidence}.
"""
from app.agents.base import append_trace, step_timer, system_prompt_with_defense
from app.agents.state import SOCState
from app.llm.factory import get_llm_client
from app.security.output_validation import ALLOWED_PROPOSED_ACTIONS, clamp_confidence, validate_proposed_action

AGENT_NAME = "incident_response_agent"

_SYSTEM_PROMPT = system_prompt_with_defense(
    "You are the Incident Response Agent for a SOC. Given the triage, threat intelligence, "
    "and risk findings, propose exactly one response action from this fixed playbook: "
    f"{sorted(ALLOWED_PROPOSED_ACTIONS)}. Provide a clear justification."
)


def run(state: SOCState) -> SOCState:
    triage = state.get("triage", {})
    threat_intel = state.get("threat_intel", {})
    risk = state.get("risk", {})
    llm = get_llm_client()

    prompt = f"TRIAGE: {triage}\nTHREAT_INTEL: {threat_intel}\nRISK: {risk}"

    with step_timer() as timing:
        result = llm.generate_structured(_SYSTEM_PROMPT, prompt, task="incident_response")

    validated_action = validate_proposed_action(result.get("proposed_action", "escalate_to_analyst"))
    result["proposed_action"] = validated_action
    result["confidence"] = clamp_confidence(result.get("confidence", 0.5))
    state["proposed_action"] = result

    append_trace(
        state,
        agent_name=AGENT_NAME,
        step="incident_response",
        reasoning=result.get("justification", ""),
        input_summary=f"risk_score={risk.get('risk_score', 0)}",
        output_summary=str(result),
        confidence=result["confidence"],
        duration_ms=timing["ms"],
    )
    return state
