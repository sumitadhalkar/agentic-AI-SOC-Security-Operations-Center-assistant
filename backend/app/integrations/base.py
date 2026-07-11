"""
File: app/integrations/base.py
Purpose: Shared result type and mock/real switch for every enterprise
integration adapter (SIEM, EDR, firewall, SOAR, identity provider). Real
adapters require enterprise licenses/credentials we don't have in a demo
environment, so every adapter checks `use_mock_integrations` and returns
realistic fixture data instead of failing closed.
"""
from dataclasses import dataclass, field

from app.core.config import get_settings
from app.core.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class ActionResult:
    success: bool
    action: str
    target: str
    message: str
    used_mock: bool
    details: dict = field(default_factory=dict)


def integration_is_mocked(has_credentials: bool) -> bool:
    settings = get_settings()
    mocked = settings.use_mock_integrations or not has_credentials
    if mocked:
        logger.info("Integration running in MOCK mode (use_mock_integrations=%s, has_credentials=%s)",
                    settings.use_mock_integrations, has_credentials)
    return mocked
