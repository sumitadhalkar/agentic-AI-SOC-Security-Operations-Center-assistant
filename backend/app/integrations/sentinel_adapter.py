"""
File: app/integrations/sentinel_adapter.py
Purpose: Microsoft Sentinel SIEM adapter. Real mode would call the Sentinel
Incidents REST API (via Azure AD app credentials); mock mode returns
normalized alert fixtures shaped exactly like AlertIngest so the ingestion
pipeline behaves identically either way.
"""
from app.core.config import get_settings
from app.integrations.base import integration_is_mocked
from app.core.logging_config import get_logger

logger = get_logger(__name__)

_MOCK_ALERTS = [
    {
        "external_id": "sentinel-inc-10021",
        "source": "microsoft_sentinel",
        "title": "Multiple failed sign-ins followed by success from new location",
        "description": "User account jdoe@techcorp.com had 12 failed sign-ins from 185.220.101.7 "
        "followed by a successful sign-in from the same IP, a location never seen before for this user.",
        "severity": "high",
        "entity_ip": "185.220.101.7",
        "entity_user": "jdoe@techcorp.com",
        "entity_host": "",
        "raw_payload": {"providerAlertType": "IdentityProtection", "riskLevel": "high"},
    },
    {
        "external_id": "sentinel-inc-10022",
        "source": "microsoft_sentinel",
        "title": "Suspicious PowerShell execution with encoded command",
        "description": "Host FIN-WKS-014 executed powershell.exe -enc with a base64 encoded command "
        "shortly after opening an email attachment invoice_8831.docm.",
        "severity": "critical",
        "entity_ip": "",
        "entity_user": "",
        "entity_host": "FIN-WKS-014",
        "raw_payload": {"providerAlertType": "EndpointBehavioral", "mitreTechniques": ["T1059", "T1566"]},
    },
]


def fetch_alerts() -> list[dict]:
    settings = get_settings()
    if integration_is_mocked(has_credentials=bool(settings.ms_sentinel_client_secret)):
        logger.info("Sentinel adapter: returning %d mock alert(s).", len(_MOCK_ALERTS))
        return _MOCK_ALERTS

    # Real mode (requires MS_SENTINEL_WORKSPACE_ID / client secret / Azure AD app registration):
    # GET https://management.azure.com/{workspace_resource_id}/providers/Microsoft.SecurityInsights/incidents
    # with an Azure AD bearer token scoped to https://management.azure.com/.default
    raise NotImplementedError(
        "Live Microsoft Sentinel integration requires an Azure AD app registration and "
        "Sentinel Reader/Contributor role - configure MS_SENTINEL_WORKSPACE_ID and "
        "MS_SENTINEL_CLIENT_SECRET, and set USE_MOCK_INTEGRATIONS=false to enable."
    )
