"""
File: app/integrations/defender_adapter.py
Purpose: Microsoft Defender for Endpoint adapter - a second EDR alert
source alongside Sentinel, demonstrating multi-source alert normalization.
"""
from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.integrations.base import integration_is_mocked

logger = get_logger(__name__)

_MOCK_ALERTS = [
    {
        "external_id": "defender-alert-77102",
        "source": "microsoft_defender",
        "title": "Ransomware-linked file encryption behavior detected",
        "description": "Host HR-LAPTOP-33 exhibited mass file rename/encryption behavior consistent with "
        "ransomware, affecting 214 files in C:\\Users\\hbennett\\Documents within 90 seconds.",
        "severity": "critical",
        "entity_ip": "",
        "entity_user": "hbennett",
        "entity_host": "HR-LAPTOP-33",
        "raw_payload": {"category": "Ransomware", "detectionSource": "AntivirusBehavior"},
    },
]


def fetch_alerts() -> list[dict]:
    settings = get_settings()
    if integration_is_mocked(has_credentials=bool(settings.entra_client_secret)):
        logger.info("Defender adapter: returning %d mock alert(s).", len(_MOCK_ALERTS))
        return _MOCK_ALERTS

    # Real mode: GET https://api.securitycenter.microsoft.com/api/alerts using a Microsoft
    # Graph Security API bearer token scoped to SecurityEvents.Read.All.
    raise NotImplementedError(
        "Live Microsoft Defender integration requires an Entra ID app registration with "
        "SecurityEvents.Read.All - set USE_MOCK_INTEGRATIONS=false to enable."
    )
