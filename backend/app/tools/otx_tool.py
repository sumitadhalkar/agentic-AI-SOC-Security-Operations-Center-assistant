"""
File: app/tools/otx_tool.py
Purpose: Pulse/indicator context lookup via AlienVault OTX, with a
deterministic mock fallback.
"""
from app.core.config import get_settings
from app.tools.base import ToolResult, safe_get, timed_call
from app.tools.mock_utils import deterministic_bool, deterministic_ratio


def _real_lookup(indicator: str, indicator_type: str = "IPv4"):
    settings = get_settings()
    url = f"https://otx.alienvault.com/api/v1/indicators/{indicator_type}/{indicator}/general"
    data = safe_get(url, params={}, headers={"X-OTX-API-KEY": settings.otx_api_key})
    return data, False


def _mock_lookup(indicator: str, indicator_type: str = "IPv4"):
    has_pulses = deterministic_bool(f"otx:{indicator}", true_probability=0.4)
    pulse_count = int(deterministic_ratio(f"otx-count:{indicator}") * 8) if has_pulses else 0
    return {
        "indicator": indicator,
        "type": indicator_type,
        "pulse_count": pulse_count,
        "pulses": [f"Mock-Pulse-{i}: suspected {indicator_type} activity cluster" for i in range(pulse_count)],
    }, True


def lookup_indicator(indicator: str, indicator_type: str = "IPv4") -> ToolResult:
    settings = get_settings()
    if not settings.use_mock_integrations and settings.otx_api_key:
        return timed_call("alienvault_otx", _real_lookup, indicator, indicator_type)
    return timed_call("alienvault_otx", _mock_lookup, indicator, indicator_type)
