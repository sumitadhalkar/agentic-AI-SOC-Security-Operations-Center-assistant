"""
File: tests/test_agents.py
Purpose: End-to-end tests of the LangGraph multi-agent pipeline using the
deterministic MockLLMClient (LLM_PROVIDER=mock, set in conftest.py) - no
network calls, no API key, fully reproducible.
"""
from app.agents.graph import run_pipeline

_BENIGN_ALERT = {
    "title": "Scheduled antivirus scan completed",
    "description": "Routine scheduled scan on approved whitelisted software completed with no findings; "
    "this is a known good maintenance window activity.",
    "source": "microsoft_defender",
    "severity": "low",
    "entity_ip": "",
    "entity_user": "",
    "entity_host": "MAINT-HOST-01",
}

_RANSOMWARE_ALERT = {
    "title": "Ransomware-linked file encryption behavior detected",
    "description": "Host HR-LAPTOP-33 exhibited mass file encryption behavior consistent with ransomware, "
    "credential dump activity observed, and lateral movement to a domain controller.",
    "source": "microsoft_defender",
    "severity": "critical",
    "entity_ip": "185.220.101.7",
    "entity_user": "hbennett",
    "entity_host": "HR-LAPTOP-33",
}


def test_pipeline_dismisses_benign_alert_as_false_positive():
    final_state = run_pipeline(_BENIGN_ALERT)

    assert final_state["is_false_positive"] is True
    assert final_state["triage"]["priority"] in {"low", "medium"}
    # False-positive branch skips straight to report generation - no proposed action.
    assert final_state.get("proposed_action") is None or final_state["proposed_action"] == {}
    assert len(final_state["traces"]) >= 2  # at least planning + triage ran


def test_pipeline_escalates_high_severity_alert_and_requires_approval():
    final_state = run_pipeline(_RANSOMWARE_ALERT)

    assert final_state["is_false_positive"] is False
    assert final_state["risk"]["risk_score"] > 50
    assert final_state["proposed_action"]["proposed_action"] in {
        "isolate_host", "escalate_to_analyst", "preserve_forensic_evidence",
    }
    assert final_state["governance"]["requires_human_approval"] is True
    assert final_state["report"]  # report generation ran and produced text


def test_pipeline_agent_traces_are_explainable():
    final_state = run_pipeline(_RANSOMWARE_ALERT)
    traces = final_state["traces"]

    agent_names = {t["agent_name"] for t in traces}
    assert "planning_agent" in agent_names
    assert "triage_agent" in agent_names
    assert "risk_scoring_agent" in agent_names

    for trace in traces:
        assert 0.0 <= trace["confidence_score"] <= 1.0
        assert trace["reasoning"]  # every step must explain itself
