"""
File: app/tools/nvd_tool.py
Purpose: CVE lookup via the NIST National Vulnerability Database, with a
deterministic mock fallback returning a realistically-shaped CVE record.
"""
from app.core.config import get_settings
from app.security.input_validation import is_valid_cve_id
from app.tools.base import ToolResult, safe_get, timed_call
from app.tools.mock_utils import deterministic_ratio


def _real_lookup(cve_id: str):
    if not is_valid_cve_id(cve_id):
        raise ValueError(f"'{cve_id}' is not a valid CVE identifier.")
    settings = get_settings()
    headers = {"apiKey": settings.nvd_api_key} if settings.nvd_api_key else {}
    data = safe_get(
        "https://services.nvd.nist.gov/rest/json/cves/2.0",
        params={"cveId": cve_id},
        headers=headers,
    )
    return data, False


def _mock_lookup(cve_id: str):
    if not is_valid_cve_id(cve_id):
        raise ValueError(f"'{cve_id}' is not a valid CVE identifier.")
    severity_score = round(3.0 + deterministic_ratio(f"nvd:{cve_id}") * 7.0, 1)
    severity_label = "LOW" if severity_score < 4 else "MEDIUM" if severity_score < 7 else "HIGH" if severity_score < 9 else "CRITICAL"
    return {
        "cve_id": cve_id.upper(),
        "cvss_v3_score": severity_score,
        "severity": severity_label,
        "description": f"Mock NVD record for {cve_id.upper()} - remote exploitation vector, "
        f"CVSS v3 base score {severity_score}.",
    }, True


def lookup_cve(cve_id: str) -> ToolResult:
    settings = get_settings()
    if not settings.use_mock_integrations and settings.nvd_api_key:
        return timed_call("nvd", _real_lookup, cve_id)
    return timed_call("nvd", _mock_lookup, cve_id)
