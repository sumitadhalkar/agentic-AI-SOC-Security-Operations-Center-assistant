"""
File: app/rag/knowledge_graph.py
Purpose: A lightweight in-memory knowledge graph over MITRE ATT&CK tactics
and techniques (and, optionally, resolved incidents), used by the MITRE
Mapping UI page and the Threat Intelligence Agent to answer "what else is
related to this technique" without a graph database dependency.

Nodes: tactic:<name>, technique:<id>, incident:<id>
Edges: tactic -> technique (belongs_to), technique -> technique (co_occurs_with,
       inferred from techniques that appear together on the same incident)
"""
import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

_MITRE_DATA_PATH = Path(__file__).parent / "knowledge_data" / "mitre_attack.json"


class KnowledgeGraph:
    def __init__(self) -> None:
        self._edges: dict[str, set[str]] = defaultdict(set)
        self._node_labels: dict[str, str] = {}
        self._build_from_mitre()

    def _add_edge(self, a: str, b: str) -> None:
        self._edges[a].add(b)
        self._edges[b].add(a)

    def _build_from_mitre(self) -> None:
        techniques = json.loads(_MITRE_DATA_PATH.read_text(encoding="utf-8"))
        for technique in techniques:
            technique_node = f"technique:{technique['id']}"
            self._node_labels[technique_node] = technique["name"]
            for tactic_name in [t.strip() for t in technique["tactic"].split(",")]:
                tactic_node = f"tactic:{tactic_name}"
                self._node_labels[tactic_node] = tactic_name
                self._add_edge(tactic_node, technique_node)

    def add_incident_techniques(self, incident_id: int, technique_ids: list[str]) -> None:
        """Links an incident to the techniques it was mapped to, and infers
        co-occurrence edges between those techniques for this incident."""
        incident_node = f"incident:{incident_id}"
        self._node_labels[incident_node] = f"Incident #{incident_id}"
        technique_nodes = [f"technique:{tid}" for tid in technique_ids]
        for node in technique_nodes:
            self._add_edge(incident_node, node)
        for i, node_a in enumerate(technique_nodes):
            for node_b in technique_nodes[i + 1:]:
                self._add_edge(node_a, node_b)

    def get_related(self, node_id: str) -> list[dict]:
        return [
            {"id": neighbor, "label": self._node_labels.get(neighbor, neighbor)}
            for neighbor in sorted(self._edges.get(node_id, set()))
        ]

    def get_related_techniques(self, technique_id: str) -> list[dict]:
        return [n for n in self.get_related(f"technique:{technique_id}") if n["id"].startswith("technique:")]


@lru_cache
def get_knowledge_graph() -> KnowledgeGraph:
    return KnowledgeGraph()
