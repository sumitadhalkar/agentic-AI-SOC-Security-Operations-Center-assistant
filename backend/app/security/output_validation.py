"""
File: app/security/output_validation.py
Purpose: Never trust raw LLM output. This module (1) redacts anything that
looks like a leaked secret before it is logged or displayed, and (2)
clamps/validates numeric and enum fields agents pull out of LLM JSON so a
hallucinated value (risk_score: 99999, proposed_action: "delete_database")
can never reach the Human Approval queue or audit log unchecked.
"""
import re
from typing import Iterable

from app.core.logging_config import get_logger

logger = get_logger(__name__)

_SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS access key
    re.compile(r"sk-[A-Za-z0-9]{20,}"),  # generic "sk-" style API key
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),  # Google API key
    re.compile(r"ghp_[A-Za-z0-9]{36}"),  # GitHub PAT
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]

ALLOWED_PROPOSED_ACTIONS = {
    "isolate_host",
    "disable_user_account",
    "force_password_reset",
    "block_outbound_ip",
    "block_dns_domain",
    "revoke_cloud_session",
    "escalate_to_analyst",
    "notify_soc_lead",
    "preserve_forensic_evidence",
    "no_action_required",
}


def redact_secrets(text: str) -> str:
    redacted = text
    for pattern in _SECRET_PATTERNS:
        if pattern.search(redacted):
            logger.warning("Redacted a potential secret pattern (%s) from LLM output before logging/display.", pattern.pattern)
        redacted = pattern.sub("[REDACTED_SECRET]", redacted)
    return redacted


def clamp_score(value, minimum: float = 0.0, maximum: float = 100.0) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return minimum
    return max(minimum, min(maximum, numeric))


def clamp_confidence(value) -> float:
    return clamp_score(value, minimum=0.0, maximum=1.0)


def validate_proposed_action(action: str, allowed: Iterable[str] = ALLOWED_PROPOSED_ACTIONS) -> str:
    """Falls back to the safest option (escalate to a human) if the LLM
    invents an action outside the approved playbook."""
    if action in allowed:
        return action
    logger.warning("LLM proposed an out-of-policy action '%s' - falling back to escalate_to_analyst.", action)
    return "escalate_to_analyst"
