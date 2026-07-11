"""
File: app/agents/state.py
Purpose: The shared state object that flows through every node of the
LangGraph SOC pipeline. Using an explicit TypedDict (rather than letting
agents mutate a free-form dict) keeps the graph's data contract auditable.
"""
from typing import Any, TypedDict


class SOCState(TypedDict, total=False):
    alert: dict[str, Any]  # normalized alert fields (title, description, entities...)

    plan: dict[str, Any]
    triage: dict[str, Any]
    is_false_positive: bool

    investigation: dict[str, Any]  # reputation/tool findings (VirusTotal, AbuseIPDB, OTX)
    threat_intel: dict[str, Any]  # RAG-grounded synthesis + MITRE mapping
    risk: dict[str, Any]

    reflection: dict[str, Any]
    reinvestigation_count: int

    governance: dict[str, Any]
    proposed_action: dict[str, Any]

    report: str
    traces: list[dict[str, Any]]
