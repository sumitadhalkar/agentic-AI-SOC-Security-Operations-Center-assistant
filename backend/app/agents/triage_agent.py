"""
File: app/agents/triage_agent.py
Purpose: Alert Triage Agent - the first LLM-backed decision point. Judges
whether an alert is a likely false positive (dismiss without burning
analyst time) or genuine and worth full investigation. This is where
TechCorp's 85% false-positive rate gets compressed.

Responsibilities: false-positive judgment, initial threat categorization.
Inputs: state["alert"].
Outputs: state["triage"], state["is_false_positive"].
Tools: none directly (LLM reasoning only).
Memory: none per-call (long-term pattern memory is a documented extension
point - see app/memory/long_term_memory.py).
Prompt strategy: alert data wrapped as untrusted data, JSON-structured output.
Failure handling: on LLM parse failure, fails safe to "not a false positive"
so a genuine incident is never silently dismissed.
"""
from app.agents.base import append_trace, build_alert_context, step_timer, system_prompt_with_defense
from app.agents.state import SOCState
from app.llm.factory import get_llm_client
from app.security.output_validation import clamp_confidence

AGENT_NAME = "triage_agent"

_SYSTEM_PROMPT = system_prompt_with_defense(
    "You are the Alert Triage Agent for a SOC. Given a security alert, decide if it is "
    "likely a false positive and classify its threat category and priority. Be conservative: "
    "only mark something a false positive when there is clear evidence of routine/benign activity."
)


def run(state: SOCState) -> SOCState:
    alert = state["alert"]
    context, is_suspicious = build_alert_context(alert)
    llm = get_llm_client()

    with step_timer() as timing:
        result = llm.generate_structured(_SYSTEM_PROMPT, context, task="triage")

    if "error" in result:
        # Fail safe: never silently dismiss a genuine incident on a parse failure.
        result = {
            "is_likely_false_positive": False,
            "threat_category": "uncategorized",
            "priority": "medium",
            "confidence": 0.3,
            "reasoning": "LLM output could not be parsed - failing safe to further investigation.",
        }

    result["confidence"] = clamp_confidence(result.get("confidence", 0.5))
    state["triage"] = result
    state["is_false_positive"] = bool(result.get("is_likely_false_positive", False))

    reasoning = result.get("reasoning", "")
    if is_suspicious:
        reasoning += " [security-note: prompt-injection-like pattern detected in alert text and neutralized]"

    append_trace(
        state,
        agent_name=AGENT_NAME,
        step="triage",
        reasoning=reasoning,
        input_summary=alert.get("title", "")[:200],
        output_summary=str(result),
        confidence=result["confidence"],
        duration_ms=timing["ms"],
    )
    return state
