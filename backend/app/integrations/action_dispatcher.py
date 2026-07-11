"""
File: app/integrations/action_dispatcher.py
Purpose: Single choke point that executes a proposed action AFTER a human
analyst has approved it via the Approval API. This is intentionally the
only place in the codebase that calls containment/response adapters, so
the Human-in-the-Loop guarantee ("nothing executes without approval") is
enforced by code structure, not just convention.
"""
from typing import Callable

from app.core.logging_config import get_logger
from app.integrations import (
    crowdstrike_adapter,
    email_gateway_adapter,
    entra_id_adapter,
    palo_alto_adapter,
    soar_adapter,
)
from app.integrations.base import ActionResult

logger = get_logger(__name__)


def _no_action(target: str) -> ActionResult:
    return ActionResult(
        success=True, action="no_action_required", target=target,
        message="No automated action required.", used_mock=True, details={},
    )


def _escalate(target: str) -> ActionResult:
    return ActionResult(
        success=True, action="escalate_to_analyst", target=target,
        message=f"Escalated '{target}' to a senior analyst for manual handling.",
        used_mock=True, details={},
    )


_DISPATCH_TABLE: dict[str, Callable[[str], ActionResult]] = {
    "isolate_host": crowdstrike_adapter.isolate_host,
    "preserve_forensic_evidence": crowdstrike_adapter.preserve_evidence,
    "disable_user_account": entra_id_adapter.disable_user_account,
    "force_password_reset": entra_id_adapter.force_password_reset,
    "revoke_cloud_session": entra_id_adapter.revoke_cloud_session,
    "block_outbound_ip": palo_alto_adapter.block_outbound_ip,
    "block_dns_domain": palo_alto_adapter.block_dns_domain,
    "quarantine_email": email_gateway_adapter.quarantine_email,
    "no_action_required": _no_action,
    "escalate_to_analyst": _escalate,
}


def execute_approved_action(action: str, target: str, incident_id: int) -> ActionResult:
    if action == "notify_soc_lead":
        result = soar_adapter.notify_soc_lead(incident_id, target)
    else:
        handler = _DISPATCH_TABLE.get(action)
        if handler is None:
            logger.warning("No dispatcher registered for action '%s' - escalating instead.", action)
            handler = _escalate
        result = handler(target)

    logger.info(
        "Executed approved action '%s' on target '%s' for incident #%s -> success=%s",
        action, target, incident_id, result.success,
    )
    return result
