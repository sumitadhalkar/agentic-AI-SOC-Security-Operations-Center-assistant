"""
File: app/agents/reflection_agent.py
Purpose: Reflection Agent - the self-critique loop. Checks the pipeline's
own findings for internal inconsistency (e.g. triage said "likely false
positive" but risk scoring came back high) and can send the state back
to the Investigation Agent for one bounded re-investigation pass rather
than silently propagating a contradictory result to a human.

Responsibilities: consistency check over triage/investigation/risk.
Outputs: state["reflection"] = {needs_reinvestigation, concerns}.
Failure handling: reinvestigation is capped (see graph.py) to prevent
infinite loops - after the cap, the agent proceeds with a flagged concern
rather than looping forever.
"""
from app.agents.base import append_trace, step_timer
from app.agents.state import SOCState

AGENT_NAME = "reflection_agent"

MAX_REINVESTIGATIONS = 1


def run(state: SOCState) -> SOCState:
    triage = state.get("triage", {})
    risk = state.get("risk", {})
    reinvestigation_count = state.get("reinvestigation_count", 0)

    with step_timer() as timing:
        concerns = []
        risk_score = risk.get("risk_score", 0)
        is_false_positive = state.get("is_false_positive", False)

        if is_false_positive and risk_score >= 50:
            concerns.append(
                f"Inconsistency: triage flagged likely false positive but risk score is {risk_score} (>=50)."
            )
        if not is_false_positive and risk_score < 10 and triage.get("confidence", 0) > 0.7:
            concerns.append(
                "Inconsistency: triage found a genuine threat but composite risk score is near zero."
            )

        needs_reinvestigation = bool(concerns) and reinvestigation_count < MAX_REINVESTIGATIONS

    state["reflection"] = {
        "concerns": concerns,
        "needs_reinvestigation": needs_reinvestigation,
        "is_consistent": not concerns,
    }
    if needs_reinvestigation:
        state["reinvestigation_count"] = reinvestigation_count + 1

    reasoning = (
        "No inconsistencies found between triage, investigation, and risk scoring."
        if not concerns
        else f"Found {len(concerns)} inconsistency concern(s): {'; '.join(concerns)}. "
        f"Re-investigation {'triggered' if needs_reinvestigation else 'skipped (cap reached)'}."
    )

    append_trace(
        state,
        agent_name=AGENT_NAME,
        step="reflection",
        reasoning=reasoning,
        input_summary=f"risk_score={risk_score}, is_false_positive={is_false_positive}",
        output_summary=str(state["reflection"]),
        confidence=1.0 if not concerns else 0.6,
        duration_ms=timing["ms"],
    )
    return state
