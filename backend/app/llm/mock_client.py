"""
File: app/llm/mock_client.py
Purpose: Deterministic, no-API-key LLM implementation so the whole platform
(agents, RAG, API, UI) runs and demos with zero cost and zero external
dependency. It is NOT a stub - it does real keyword/heuristic reasoning
over the prompt text so triage/risk/investigation output stays internally
consistent (a "ransomware" alert scores high risk, a routine login doesn't).
"""
import hashlib
import re
from typing import List

from app.llm.base import LLMClient

_HIGH_SEVERITY_KEYWORDS = [
    "ransomware", "exfiltration", "lateral movement", "privilege escalation",
    "command and control", "c2 ", "credential dump", "mimikatz", "encrypted files",
    "data exfil", "domain admin", "golden ticket",
]
_MEDIUM_SEVERITY_KEYWORDS = [
    "malware", "phishing", "suspicious login", "brute force", "unusual process",
    "unauthorized access", "beacon", "impossible travel", "disabled antivirus",
]
_FALSE_POSITIVE_KEYWORDS = [
    "scheduled scan", "known good", "internal test", "maintenance window",
    "whitelisted", "approved software", "false positive", "test alert",
]

_THREAT_CATEGORY_MAP = {
    "phishing": ["phishing", "malicious link", "spoofed email", "credential harvest"],
    "malware": ["malware", "trojan", "worm", "virus signature"],
    "ransomware": ["ransomware", "encrypted files", "ransom note"],
    "credential_theft": ["credential dump", "mimikatz", "password spray", "credential theft"],
    "insider_threat": ["insider", "unusual data access", "after-hours access"],
    "dns_attack": ["dns tunneling", "dns exfiltration", "dga domain"],
    "data_exfiltration": ["exfiltration", "data exfil", "large upload", "unusual outbound transfer"],
    "lateral_movement": ["lateral movement", "pass-the-hash", "psexec", "wmi execution"],
    "privilege_escalation": ["privilege escalation", "golden ticket", "token impersonation"],
    "cloud_attack": ["cloud", "iam misconfiguration", "s3 bucket", "azure ad anomaly"],
    "command_and_control": ["command and control", "c2 ", "beacon", "callback domain"],
}


def _deterministic_unit_float(*parts: str) -> float:
    """Hash-based pseudo-random float in [0, 1), stable across runs."""
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def _score_severity(text: str) -> float:
    text_lower = text.lower()
    score = 20.0
    score += 25.0 * sum(1 for kw in _HIGH_SEVERITY_KEYWORDS if kw in text_lower)
    score += 12.0 * sum(1 for kw in _MEDIUM_SEVERITY_KEYWORDS if kw in text_lower)
    score -= 30.0 * sum(1 for kw in _FALSE_POSITIVE_KEYWORDS if kw in text_lower)
    return max(0.0, min(100.0, score))


def _guess_threat_category(text: str) -> str:
    text_lower = text.lower()
    best_category, best_hits = "uncategorized", 0
    for category, keywords in _THREAT_CATEGORY_MAP.items():
        hits = sum(1 for kw in keywords if kw in text_lower)
        if hits > best_hits:
            best_category, best_hits = category, hits
    return best_category


class MockLLMClient(LLMClient):
    """Rule-based stand-in for a real LLM. Every method is deterministic:
    same input text always produces the same output, which makes agent
    behavior reproducible in tests and demos."""

    def generate_text(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        category = _guess_threat_category(user_prompt)
        severity = _score_severity(user_prompt)
        return (
            f"[mock-llm narrative] Based on the provided context, this appears to be a "
            f"'{category}'-type event with an estimated severity score of {severity:.0f}/100. "
            "No live LLM is configured (LLM_PROVIDER=mock); set GEMINI_API_KEY and "
            "LLM_PROVIDER=gemini for live reasoning."
        )

    def generate_structured(
        self, system_prompt: str, user_prompt: str, task: str, temperature: float = 0.2
    ) -> dict:
        builder = _TASK_BUILDERS.get(task, _build_generic)
        return builder(user_prompt)

    def embed(self, texts: List[str]) -> List[List[float]]:
        # Deterministic 32-dim pseudo-embedding derived from token hashing.
        # Good enough for local vector similarity demos without any API key.
        vectors: List[List[float]] = []
        for text in texts:
            tokens = re.findall(r"[a-z0-9]+", text.lower())
            vector = [0.0] * 32
            for token in tokens:
                digest = hashlib.sha256(token.encode("utf-8")).digest()
                for i in range(32):
                    vector[i] += digest[i % len(digest)] / 255.0
            norm = sum(v * v for v in vector) ** 0.5 or 1.0
            vectors.append([v / norm for v in vector])
        return vectors


def _build_triage(prompt: str) -> dict:
    severity = _score_severity(prompt)
    is_false_positive = severity < 25.0
    priority = "low" if severity < 30 else "medium" if severity < 55 else "high" if severity < 80 else "critical"
    category = _guess_threat_category(prompt)
    return {
        "is_likely_false_positive": is_false_positive,
        "threat_category": category,
        "priority": priority,
        "confidence": round(0.55 + _deterministic_unit_float(prompt, "triage") * 0.4, 2),
        "reasoning": (
            f"Keyword analysis found {'strong' if severity > 55 else 'limited'} indicators of "
            f"'{category}' activity; heuristic severity score {severity:.0f}/100."
        ),
    }


def _build_threat_intel(prompt: str) -> dict:
    category = _guess_threat_category(prompt)
    ip_matches = re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", prompt)
    return {
        "iocs": ip_matches[:5],
        "threat_actor_context": f"No confirmed attribution; pattern consistent with generic {category} tooling.",
        "related_cves": [],
        "confidence": round(0.4 + _deterministic_unit_float(prompt, "ti") * 0.3, 2),
        "reasoning": f"Extracted {len(ip_matches)} IP-like indicators from context for correlation.",
    }


def _build_risk_scoring(prompt: str) -> dict:
    severity = _score_severity(prompt)
    return {
        "risk_score": round(severity, 1),
        "factors": [
            {"factor": "keyword_severity_analysis", "weight": 0.6},
            {"factor": "asset_criticality_unknown_default_medium", "weight": 0.4},
        ],
        "confidence": round(0.5 + _deterministic_unit_float(prompt, "risk") * 0.35, 2),
        "reasoning": f"Composite heuristic risk score of {severity:.0f}/100 from alert context keywords.",
    }


def _build_incident_response(prompt: str) -> dict:
    category = _guess_threat_category(prompt)
    action_map = {
        "ransomware": "isolate_host",
        "malware": "isolate_host",
        "phishing": "disable_user_account",
        "credential_theft": "force_password_reset",
        "data_exfiltration": "block_outbound_ip",
        "command_and_control": "block_outbound_ip",
        "lateral_movement": "isolate_host",
        "privilege_escalation": "disable_user_account",
        "cloud_attack": "revoke_cloud_session",
        "dns_attack": "block_dns_domain",
        "insider_threat": "disable_user_account",
    }
    proposed_action = action_map.get(category, "escalate_to_analyst")
    return {
        "recommended_actions": [proposed_action, "notify_soc_lead", "preserve_forensic_evidence"],
        "proposed_action": proposed_action,
        "justification": f"Category '{category}' maps to standard containment playbook action '{proposed_action}'.",
        "confidence": round(0.55 + _deterministic_unit_float(prompt, "ir") * 0.35, 2),
    }


def _build_generic(prompt: str) -> dict:
    return {
        "summary": "Mock LLM generic response - no task-specific heuristic registered.",
        "confidence": round(_deterministic_unit_float(prompt, "generic"), 2),
    }


_TASK_BUILDERS = {
    "triage": _build_triage,
    "threat_intel": _build_threat_intel,
    "risk_scoring": _build_risk_scoring,
    "incident_response": _build_incident_response,
}
