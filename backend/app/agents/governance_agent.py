"""
File: app/agents/governance_agent.py
Purpose: Governance Agent - the policy safety gate. Distinct from the
Reflection Agent (which checks findings for internal consistency), this
agent enforces hard organizational policy on the PROPOSED ACTION itself:
every action requires human approval, and low-confidence proposals are
downgraded to a safe default rather than presented to an analyst as if
the AI were confident.

Responsibilities: policy enforcement on the proposed action.
Inputs: state["proposed_action"].
Outputs: state["governance"] = {requires_human_approval, downgraded, ...}.
Failure handling: any proposed action outside the fixed playbook, or below
the confidence floor, is downgraded to "escalate_to_analyst".
"""
from app.agents.base import append_trace, step_timer
from app.agents.state import SOCState
from app.security.output_validation import validate_proposed_action

AGENT_NAME = "governance_agent"

_MIN_CONFIDENCE_FOR_AUTOMATED_ACTION = 0.5


def run(state: SOCState) -> SOCState:
    proposed = state.get("proposed_action", {})

    with step_timer() as timing:
        action = proposed.get("proposed_action", "escalate_to_analyst")
        confidence = proposed.get("confidence", 0.0)
        downgraded = False

        validated_action = validate_proposed_action(action)
        if validated_action != action:
            downgraded = True

        if confidence < _MIN_CONFIDENCE_FOR_AUTOMATED_ACTION and validated_action != "escalate_to_analyst":
            validated_action = "escalate_to_analyst"
            downgraded = True

        # Core HITL policy: every action except a genuine no-op requires human sign-off.
        requires_human_approval = validated_action != "no_action_required"

    proposed["proposed_action"] = validated_action
    state["proposed_action"] = proposed
    state["governance"] = {
        "requires_human_approval": requires_human_approval,
        "downgraded": downgraded,
        "policy": "all_actions_require_human_approval_except_no_action",
    }

    reasoning = (
        f"Action '{validated_action}' {'downgraded from a lower-confidence/out-of-policy proposal ' if downgraded else ''}"
        f"requires_human_approval={requires_human_approval} per standing HITL policy."
    )

    append_trace(
        state,
        agent_name=AGENT_NAME,
        step="governance",
        reasoning=reasoning,
        input_summary=str(proposed)[:300],
        output_summary=str(state["governance"]),
        confidence=1.0,
        duration_ms=timing["ms"],
    )
    return state
