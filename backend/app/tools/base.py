"""
File: app/tools/base.py
Purpose: Shared contract for every agent tool. Tools are the only way
agents touch the outside world, so every tool call is validated, timed,
and returns a uniform ToolResult the Governance Agent and audit log can
reason about consistently.
"""
import time
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx

from app.core.logging_config import get_logger

logger = get_logger(__name__)

_HTTP_TIMEOUT_SECONDS = 8.0


@dataclass
class ToolResult:
    tool_name: str
    success: bool
    data: dict = field(default_factory=dict)
    used_mock: bool = False
    error: Optional[str] = None
    duration_ms: int = 0


def timed_call(tool_name: str, fn, *args, **kwargs) -> ToolResult:
    start = time.perf_counter()
    try:
        data, used_mock = fn(*args, **kwargs)
        duration_ms = int((time.perf_counter() - start) * 1000)
        return ToolResult(tool_name=tool_name, success=True, data=data, used_mock=used_mock, duration_ms=duration_ms)
    except Exception as exc:  # noqa: BLE001 - tool failures must never crash an agent
        duration_ms = int((time.perf_counter() - start) * 1000)
        logger.warning("Tool '%s' failed: %s", tool_name, exc)
        return ToolResult(tool_name=tool_name, success=False, error=str(exc), duration_ms=duration_ms)


def safe_get(url: str, params: dict, headers: dict) -> dict:
    """A single hardened HTTP GET used by every real (non-mock) tool adapter."""
    with httpx.Client(timeout=_HTTP_TIMEOUT_SECONDS) as client:
        response = client.get(url, params=params, headers=headers)
        response.raise_for_status()
        return response.json()
