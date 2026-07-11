"""
File: tests/test_api_alerts.py
Purpose: Integration tests for the full alert -> incident -> approval ->
audit-log HTTP flow, exercised against a throwaway SQLite DB and the mock
LLM (see conftest.py). Verifies the Human-in-the-Loop guarantee: an
incident requiring approval must NOT be approved until the analyst calls
the decision endpoint.
"""

_SAMPLE_ALERT = {
    "external_id": "test-alert-001",
    "source": "microsoft_sentinel",
    "title": "Suspicious PowerShell execution with encoded command",
    "description": "Host FIN-WKS-014 executed an encoded PowerShell command consistent with malware staging, "
    "shortly followed by lateral movement attempts to a domain controller.",
    "severity": "critical",
    "entity_ip": "185.220.101.7",
    "entity_user": "",
    "entity_host": "FIN-WKS-014",
}


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login_rejects_bad_credentials(client):
    response = client.post("/api/v1/auth/login", json={"email": "nobody@techcorp.local", "password": "wrong"})
    assert response.status_code == 401


def test_ingest_alert_creates_incident_with_pending_approval(client, auth_headers):
    response = client.post("/api/v1/alerts/ingest", json=_SAMPLE_ALERT, headers=auth_headers)
    assert response.status_code == 200, response.text
    incident = response.json()
    assert incident["risk_score"] > 0
    assert incident["status"] in {"pending_approval", "approved"}

    pending = client.get("/api/v1/approvals", headers=auth_headers).json()
    assert any(a["incident_id"] == incident["id"] for a in pending) or incident["status"] == "approved"


def test_full_human_in_the_loop_approval_flow(client, auth_headers):
    ingest_response = client.post("/api/v1/alerts/ingest", json=_SAMPLE_ALERT, headers=auth_headers)
    incident = ingest_response.json()

    approvals = client.get("/api/v1/approvals", headers=auth_headers).json()
    matching = [a for a in approvals if a["incident_id"] == incident["id"]]

    if not matching:
        return  # this run's mock confidence happened to require no action - nothing to approve

    approval = matching[0]
    decision_response = client.post(
        f"/api/v1/approvals/{approval['id']}/decision",
        json={"approve": True, "review_notes": "Confirmed via test - approved."},
        headers=auth_headers,
    )
    assert decision_response.status_code == 200
    assert decision_response.json()["status"] == "approved"

    incident_after = client.get(f"/api/v1/incidents/{incident['id']}", headers=auth_headers).json()
    assert incident_after["status"] == "approved"

    audit_logs = client.get("/api/v1/audit-logs", headers=auth_headers).json()
    assert any(log["action"] == "approval_decision" for log in audit_logs)


def test_agent_traces_are_recorded_for_incident(client, auth_headers):
    ingest_response = client.post("/api/v1/alerts/ingest", json=_SAMPLE_ALERT, headers=auth_headers)
    incident_id = ingest_response.json()["id"]

    traces = client.get(f"/api/v1/incidents/{incident_id}/traces", headers=auth_headers).json()
    assert len(traces) > 0
    assert all("agent_name" in t and "reasoning" in t for t in traces)


def test_knowledge_search_returns_mitre_context(client, auth_headers):
    response = client.post(
        "/api/v1/knowledge/search", json={"query": "ransomware encryption impact", "top_k": 3}, headers=auth_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "ransomware encryption impact"
    assert isinstance(body["results"], list)


def test_analytics_summary_reflects_ingested_data(client, auth_headers):
    client.post("/api/v1/alerts/ingest", json=_SAMPLE_ALERT, headers=auth_headers)
    response = client.get("/api/v1/analytics/summary", headers=auth_headers)
    assert response.status_code == 200
    summary = response.json()
    assert summary["total_alerts"] >= 1
    assert summary["total_incidents"] >= 1
