"""
File: app/integrations/splunk_adapter.py
Purpose: Splunk Enterprise Security adapter for notable event ingestion.
Real mode would query the Splunk REST API (/services/search/jobs against
the `notable` index); mock mode returns fixture notable events.
"""
from app.core.config import get_settings
from app.integrations.base import integration_is_mocked
from app.core.logging_config import get_logger

logger = get_logger(__name__)

_MOCK_ALERTS = [
    {
        "external_id": "splunk-notable-55031",
        "source": "splunk",
        "title": "Large outbound data transfer to unrecognized external host",
        "description": "Host DEV-DB-02 transferred 4.2 GB to external IP 103.21.244.19 over port 443 "
        "outside of the host's normal baseline traffic window (02:00-04:00 local time).",
        "severity": "high",
        "entity_ip": "103.21.244.19",
        "entity_user": "",
        "entity_host": "DEV-DB-02",
        "raw_payload": {"savedSearch": "Unusual Outbound Data Volume", "index": "notable"},
    },
]


def fetch_alerts() -> list[dict]:
    settings = get_settings()
    if integration_is_mocked(has_credentials=False):
        logger.info("Splunk adapter: returning %d mock alert(s).", len(_MOCK_ALERTS))
        return _MOCK_ALERTS

    raise NotImplementedError(
        "Live Splunk integration requires a configured Splunk REST endpoint and service "
        "account token - set USE_MOCK_INTEGRATIONS=false and provide Splunk connection "
        "settings to enable."
    )
