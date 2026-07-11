"""
File: app/agents/base.py
Purpose: Shared helpers every agent node uses: building a prompt-injection-
safe context block from alert data, timing a step, and appending an
explainability trace entry to the shared graph state.
"""
import time
from contextlib import contextmanager
from typing import Iterator

from app.agents.state import SOCState
from app.core.logging_config import get_logger
from app.security.output_validation import redact_secrets
from app.security.prompt_injection_guard import (
    SYSTEM_PROMPT_INJECTION_DEFENSE,
    screen_for_prompt_injection,
    wrap_untrusted_data,
)

logger = get_logger(__name__)


def build_alert_context(alert: dict) -> tuple[str, bool]:
    """Formats alert fields into an LLM-ready, injection-delimited block.
    Returns (context_text, is_suspicious)."""
    raw_text = (
        f"Title: {alert.get('title', '')}\n"
        f"Description: {alert.get('description', '')}\n"
        f"Source: {alert.get('source', '')}\n"
        f"Severity: {alert.get('severity', '')}\n"
        f"Entity IP: {alert.get('entity_ip', '')}\n"
        f"Entity User: {alert.get('entity_user', '')}\n"
        f"Entity Host: {alert.get('entity_host', '')}\n"
    )
    is_suspicious, _matches = screen_for_prompt_injection(raw_text)
    return wrap_untrusted_data(raw_text), is_suspicious


def system_prompt_with_defense(role_instructions: str) -> str:
    return f"{role_instructions}\n\n{SYSTEM_PROMPT_INJECTION_DEFENSE}"


def append_trace(
    state: SOCState,
    *,
    agent_name: str,
    step: str,
    reasoning: str,
    input_summary: str,
    output_summary: str,
    tool_calls: list | None = None,
    confidence: float = 0.0,
    duration_ms: int = 0,
) -> None:
    trace = {
        "agent_name": agent_name,
        "step": step,
        "reasoning": redact_secrets(reasoning)[:2000],
        "input_summary": redact_secrets(input_summary)[:1000],
        "output_summary": redact_secrets(output_summary)[:1000],
        "tool_calls": tool_calls or [],
        "confidence_score": confidence,
        "duration_ms": duration_ms,
    }
    state.setdefault("traces", []).append(trace)
    logger.info(
        "[%s:%s] confidence=%.2f duration=%dms - %s",
        agent_name, step, confidence, duration_ms, reasoning[:200],
    )


@contextmanager
def step_timer() -> Iterator[dict]:
    """Usage: `with step_timer() as timing: ...; timing['ms']` after the block."""
    timing: dict = {}
    start = time.perf_counter()
    try:
        yield timing
    finally:
        timing["ms"] = int((time.perf_counter() - start) * 1000)
