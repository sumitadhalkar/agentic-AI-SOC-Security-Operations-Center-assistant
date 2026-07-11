"""
File: app/tools/virustotal_tool.py
Purpose: Reputation lookup for IPs, domains, and file hashes via VirusTotal.
Falls back to a deterministic mock when USE_MOCK_INTEGRATIONS=true or no
VIRUSTOTAL_API_KEY is configured, so the Threat Intelligence Agent always
has something to reason over.
"""
from app.core.config import get_settings
from app.security.input_validation import is_valid_domain, is_valid_file_hash, is_valid_ip
from app.tools.base import ToolResult, safe_get, timed_call
from app.tools.mock_utils import deterministic_bool, deterministic_ratio


def _classify_indicator(indicator: str) -> str:
    if is_valid_ip(indicator):
        return "ip_address"
    if is_valid_file_hash(indicator):
        return "file"
    if is_valid_domain(indicator):
        return "domain"
    raise ValueError(f"'{indicator}' is not a valid IP, file hash, or domain.")


def _real_lookup(indicator: str):
    settings = get_settings()
    indicator_type = _classify_indicator(indicator)
    endpoint_map = {"ip_address": "ip_addresses", "file": "files", "domain": "domains"}
    url = f"https://www.virustotal.com/api/v3/{endpoint_map[indicator_type]}/{indicator}"
    data = safe_get(url, params={}, headers={"x-apikey": settings.virustotal_api_key})
    return data, False


def _mock_lookup(indicator: str):
    indicator_type = _classify_indicator(indicator)
    is_malicious = deterministic_bool(f"vt:{indicator}", true_probability=0.3)
    malicious_engines = int(deterministic_ratio(f"vt-count:{indicator}") * 15) if is_malicious else 0
    return {
        "indicator": indicator,
        "type": indicator_type,
        "verdict": "malicious" if is_malicious else "clean",
        "malicious_engine_count": malicious_engines,
        "total_engines": 70,
        "reputation": -malicious_engines if is_malicious else 5,
    }, True


def lookup_indicator(indicator: str) -> ToolResult:
    settings = get_settings()
    if not settings.use_mock_integrations and settings.virustotal_api_key:
        return timed_call("virustotal", _real_lookup, indicator)
    return timed_call("virustotal", _mock_lookup, indicator)
