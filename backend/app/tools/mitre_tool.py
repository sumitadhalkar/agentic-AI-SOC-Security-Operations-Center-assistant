"""
File: app/tools/mitre_tool.py
Purpose: MITRE ATT&CK technique lookup and mapping. Backed by the local RAG
knowledge base (app/rag/knowledge_data/mitre_attack.json) rather than an
external API - MITRE ATT&CK data is static enough to ship locally, so this
tool never needs a mock/real split.
"""
import json
from pathlib import Path

from app.tools.base import ToolResult, timed_call

_MITRE_DATA_PATH = Path(__file__).parent.parent / "rag" / "knowledge_data" / "mitre_attack.json"


def _load_techniques() -> list[dict]:
    return json.loads(_MITRE_DATA_PATH.read_text(encoding="utf-8"))


def _map_keywords_to_techniques(keywords: list[str]):
    techniques = _load_techniques()
    keyword_text = " ".join(keywords).lower()
    matches = []
    for technique in techniques:
        haystack = f"{technique['name']} {technique['description']}".lower()
        if any(keyword.lower() in haystack for keyword in keywords) or technique["name"].lower() in keyword_text:
            matches.append(technique)
    return {"matched_techniques": matches, "match_count": len(matches)}, False


def map_keywords_to_mitre(keywords: list[str]) -> ToolResult:
    return timed_call("mitre_attack", _map_keywords_to_techniques, keywords)


def get_technique_by_id(technique_id: str) -> ToolResult:
    def _lookup(tid: str):
        techniques = _load_techniques()
        for technique in techniques:
            if technique["id"].lower() == tid.lower():
                return technique, False
        raise ValueError(f"Technique '{tid}' not found in local MITRE ATT&CK dataset.")

    return timed_call("mitre_attack", _lookup, technique_id)
