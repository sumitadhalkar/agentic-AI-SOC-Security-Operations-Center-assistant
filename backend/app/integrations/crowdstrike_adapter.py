"""
File: app/integrations/crowdstrike_adapter.py
Purpose: CrowdStrike Falcon EDR adapter - host containment ("network
isolate") and forensic evidence preservation actions. These are exactly
the kind of consequential actions that must pass through the Human
Approval gate before this adapter is ever called for real.
"""
from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.integrations.base import ActionResult, integration_is_mocked

logger = get_logger(__name__)


def isolate_host(hostname: str) -> ActionResult:
    settings = get_settings()
    if integration_is_mocked(has_credentials=bool(settings.crowdstrike_client_secret)):
        logger.info("CrowdStrike adapter (mock): isolating host '%s'.", hostname)
        return ActionResult(
            success=True,
            action="isolate_host",
            target=hostname,
            message=f"[MOCK] Host '{hostname}' placed into CrowdStrike network containment.",
            used_mock=True,
            details={"containment_policy": "network_isolate", "reversible": True},
        )

    # Real mode: POST /devices/entities/devices-actions/v2?action_name=contain
    # against the Falcon Host API using an OAuth2 client credentials token.
    raise NotImplementedError(
        "Live CrowdStrike Falcon integration requires CROWDSTRIKE_CLIENT_ID/SECRET and "
        "the 'hosts:write' API scope - set USE_MOCK_INTEGRATIONS=false to enable."
    )


def preserve_evidence(hostname: str) -> ActionResult:
    settings = get_settings()
    if integration_is_mocked(has_credentials=bool(settings.crowdstrike_client_secret)):
        logger.info("CrowdStrike adapter (mock): triggering forensic snapshot for '%s'.", hostname)
        return ActionResult(
            success=True,
            action="preserve_forensic_evidence",
            target=hostname,
            message=f"[MOCK] Forensic memory + disk snapshot triggered for '{hostname}'.",
            used_mock=True,
            details={"snapshot_type": "full_triage_package"},
        )

    raise NotImplementedError(
        "Live forensic collection requires the Falcon Real Time Response API - "
        "set USE_MOCK_INTEGRATIONS=false with valid CrowdStrike credentials to enable."
    )
