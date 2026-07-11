"""
File: app/integrations/soar_adapter.py
Purpose: Generic SOAR (e.g. Microsoft Sentinel Playbooks / Palo Alto XSOAR)
adapter for actions that don't map to a single product - analyst
notification and playbook triggering.
"""
from app.core.logging_config import get_logger
from app.integrations.base import ActionResult, integration_is_mocked

logger = get_logger(__name__)


def notify_soc_lead(incident_id: int, summary: str) -> ActionResult:
    if integration_is_mocked(has_credentials=False):
        logger.info("SOAR adapter (mock): notifying SOC lead about incident #%s.", incident_id)
        return ActionResult(
            success=True,
            action="notify_soc_lead",
            target=f"incident-{incident_id}",
            message=f"[MOCK] SOC lead notified via SOAR notification playbook: {summary}",
            used_mock=True,
            details={"channel": "soar_notification_playbook"},
        )

    raise NotImplementedError(
        "Live SOAR notification requires a configured SOAR platform webhook/playbook trigger "
        "URL - set USE_MOCK_INTEGRATIONS=false with valid configuration to enable."
    )


def trigger_playbook(playbook_name: str, context: dict) -> ActionResult:
    if integration_is_mocked(has_credentials=False):
        logger.info("SOAR adapter (mock): triggering playbook '%s'.", playbook_name)
        return ActionResult(
            success=True,
            action=playbook_name,
            target=str(context.get("incident_id", "unknown")),
            message=f"[MOCK] SOAR playbook '{playbook_name}' triggered.",
            used_mock=True,
            details={"context": context},
        )

    raise NotImplementedError(
        "Live SOAR playbook triggering requires a configured SOAR platform - set "
        "USE_MOCK_INTEGRATIONS=false with valid configuration to enable."
    )
