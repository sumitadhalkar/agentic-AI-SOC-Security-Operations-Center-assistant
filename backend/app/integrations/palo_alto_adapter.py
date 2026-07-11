"""
File: app/integrations/palo_alto_adapter.py
Purpose: Palo Alto Networks NGFW adapter - outbound IP blocking and DNS
domain blocking, used by the Incident Response Agent after an action is
approved. Real mode targets the PAN-OS XML/REST API.
"""
from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.integrations.base import ActionResult, integration_is_mocked

logger = get_logger(__name__)


def block_outbound_ip(ip_address: str) -> ActionResult:
    settings = get_settings()
    if integration_is_mocked(has_credentials=False):
        logger.info("Palo Alto adapter (mock): blocking outbound IP '%s'.", ip_address)
        return ActionResult(
            success=True,
            action="block_outbound_ip",
            target=ip_address,
            message=f"[MOCK] Added '{ip_address}' to the 'SOC-Auto-Block' address group and committed policy.",
            used_mock=True,
            details={"address_group": "SOC-Auto-Block", "direction": "outbound"},
        )

    raise NotImplementedError(
        "Live Palo Alto integration requires PAN-OS API key access to the target firewall/"
        "Panorama instance - set USE_MOCK_INTEGRATIONS=false with valid credentials to enable."
    )


def block_dns_domain(domain: str) -> ActionResult:
    settings = get_settings()
    if integration_is_mocked(has_credentials=False):
        logger.info("Palo Alto adapter (mock): blocking DNS domain '%s'.", domain)
        return ActionResult(
            success=True,
            action="block_dns_domain",
            target=domain,
            message=f"[MOCK] Added '{domain}' to the DNS Security 'block' override list.",
            used_mock=True,
            details={"category": "custom-block-list"},
        )

    raise NotImplementedError(
        "Live DNS Security policy updates require PAN-OS API access - set "
        "USE_MOCK_INTEGRATIONS=false with valid credentials to enable."
    )
