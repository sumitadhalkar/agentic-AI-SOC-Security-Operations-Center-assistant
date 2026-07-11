"""
File: app/integrations/email_gateway_adapter.py
Purpose: Email Security Gateway adapter (e.g. Microsoft Defender for
Office 365 / Proofpoint) - used by the phishing response workflow to
quarantine a malicious message after human approval.
"""
from app.core.logging_config import get_logger
from app.integrations.base import ActionResult, integration_is_mocked

logger = get_logger(__name__)


def quarantine_email(message_id: str) -> ActionResult:
    if integration_is_mocked(has_credentials=False):
        logger.info("Email gateway adapter (mock): quarantining message '%s'.", message_id)
        return ActionResult(
            success=True,
            action="quarantine_email",
            target=message_id,
            message=f"[MOCK] Message '{message_id}' quarantined and removed from all mailboxes.",
            used_mock=True,
            details={},
        )

    raise NotImplementedError(
        "Live email quarantine requires an Email Security Gateway API integration - set "
        "USE_MOCK_INTEGRATIONS=false with valid configuration to enable."
    )
