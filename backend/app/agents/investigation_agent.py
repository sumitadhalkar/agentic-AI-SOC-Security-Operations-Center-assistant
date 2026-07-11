"""
File: app/agents/investigation_agent.py
Purpose: Investigation Agent - runs tool-calling reputation/malware-analysis
checks against the alert's entities. This is the platform's stand-in for a
dedicated Malware Analysis Agent: without a real sandbox integration,
reputation lookups (VirusTotal/AbuseIPDB/OTX) on observed IPs/hashes are
the available automated malware/IOC analysis signal.

Responsibilities: run reputation lookups per the Planning Agent's plan.
Inputs: state["alert"], state["plan"].
Outputs: state["investigation"] = {ip_reputation, otx_context, tool_calls}.
Tools: virustotal_tool, abuseipdb_tool, otx_tool (app/tools/*).
Failure handling: a failed tool call is recorded but does not halt the
pipeline - partial investigation results still reach risk scoring.
"""
from app.agents.base import append_trace, step_timer
from app.agents.state import SOCState
from app.tools import abuseipdb_tool, otx_tool, virustotal_tool

AGENT_NAME = "investigation_agent"


def run(state: SOCState) -> SOCState:
    alert = state["alert"]
    plan = state.get("plan", {})
    tool_call_log = []
    findings: dict = {}

    with step_timer() as timing:
        ip_address = alert.get("entity_ip", "")
        if plan.get("call_ip_reputation") and ip_address:
            vt_result = virustotal_tool.lookup_indicator(ip_address)
            abuse_result = abuseipdb_tool.lookup_ip(ip_address)
            otx_result = otx_tool.lookup_indicator(ip_address, indicator_type="IPv4")

            findings["ip_reputation"] = {
                "virustotal": vt_result.data,
                "abuseipdb": abuse_result.data,
                "otx": otx_result.data,
            }
            tool_call_log.extend(
                [
                    {"tool": r.tool_name, "success": r.success, "used_mock": r.used_mock, "duration_ms": r.duration_ms}
                    for r in (vt_result, abuse_result, otx_result)
                ]
            )

    state["investigation"] = findings

    is_malicious = (
        findings.get("ip_reputation", {}).get("virustotal", {}).get("verdict") == "malicious"
        or findings.get("ip_reputation", {}).get("abuseipdb", {}).get("abuseConfidenceScore", 0) > 50
    )
    reasoning = (
        f"Ran {len(tool_call_log)} reputation tool call(s) against entity_ip='{ip_address}'. "
        f"Malicious indicator found: {is_malicious}."
        if ip_address
        else "No IP entity present on this alert - reputation lookups skipped."
    )

    append_trace(
        state,
        agent_name=AGENT_NAME,
        step="investigation",
        reasoning=reasoning,
        input_summary=f"entity_ip={ip_address}",
        output_summary=str(findings)[:800],
        tool_calls=tool_call_log,
        confidence=0.8 if tool_call_log else 0.4,
        duration_ms=timing["ms"],
    )
    return state
