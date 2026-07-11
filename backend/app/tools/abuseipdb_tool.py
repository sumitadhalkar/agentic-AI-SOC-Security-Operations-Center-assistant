"""
File: app/tools/abuseipdb_tool.py
Purpose: IP abuse/reputation confidence lookup via AbuseIPDB, with a
deterministic mock fallback identical in shape to the real response.
"""
from app.core.config import get_settings
from app.security.input_validation import is_valid_ip
from app.tools.base import ToolResult, safe_get, timed_call
from app.tools.mock_utils import deterministic_ratio


def _real_lookup(ip_address: str):
    if not is_valid_ip(ip_address):
        raise ValueError(f"'{ip_address}' is not a valid IPv4 address.")
    settings = get_settings()
    data = safe_get(
        "https://api.abuseipdb.com/api/v2/check",
        params={"ipAddress": ip_address, "maxAgeInDays": 90},
        headers={"Key": settings.abuseipdb_api_key, "Accept": "application/json"},
    )
    return data, False


def _mock_lookup(ip_address: str):
    if not is_valid_ip(ip_address):
        raise ValueError(f"'{ip_address}' is not a valid IPv4 address.")
    abuse_confidence_score = int(deterministic_ratio(f"abuseipdb:{ip_address}") * 100)
    return {
        "ipAddress": ip_address,
        "abuseConfidenceScore": abuse_confidence_score,
        "isPublic": True,
        "isWhitelisted": abuse_confidence_score < 5,
        "totalReports": abuse_confidence_score // 5,
        "countryCode": "US",
    }, True


def lookup_ip(ip_address: str) -> ToolResult:
    settings = get_settings()
    if not settings.use_mock_integrations and settings.abuseipdb_api_key:
        return timed_call("abuseipdb", _real_lookup, ip_address)
    return timed_call("abuseipdb", _mock_lookup, ip_address)
