"""
File: app/integrations/entra_id_adapter.py
Purpose: Microsoft Entra ID (Azure AD) adapter - identity-side containment
actions (disable account, force password reset, revoke cloud sessions) and
the design-level OAuth2/OIDC hook for real SSO login (separate from this
platform's own JWT auth, which remains the default local auth path).
"""
from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.integrations.base import ActionResult, integration_is_mocked

logger = get_logger(__name__)


def disable_user_account(username: str) -> ActionResult:
    settings = get_settings()
    if integration_is_mocked(has_credentials=bool(settings.entra_client_secret)):
        logger.info("Entra ID adapter (mock): disabling account '%s'.", username)
        return ActionResult(
            success=True,
            action="disable_user_account",
            target=username,
            message=f"[MOCK] Account '{username}' set to accountEnabled=false in Entra ID.",
            used_mock=True,
            details={},
        )

    # Real mode: PATCH https://graph.microsoft.com/v1.0/users/{id} {"accountEnabled": false}
    # using an app-only Graph token with User.ReadWrite.All.
    raise NotImplementedError(
        "Live Entra ID account actions require an app registration with User.ReadWrite.All - "
        "set ENTRA_TENANT_ID/CLIENT_ID/CLIENT_SECRET and USE_MOCK_INTEGRATIONS=false to enable."
    )


def force_password_reset(username: str) -> ActionResult:
    settings = get_settings()
    if integration_is_mocked(has_credentials=bool(settings.entra_client_secret)):
        logger.info("Entra ID adapter (mock): forcing password reset for '%s'.", username)
        return ActionResult(
            success=True,
            action="force_password_reset",
            target=username,
            message=f"[MOCK] forceChangePasswordNextSignIn set for '{username}'.",
            used_mock=True,
            details={},
        )

    raise NotImplementedError(
        "Live password reset requires Graph User.ReadWrite.All - configure Entra credentials "
        "and set USE_MOCK_INTEGRATIONS=false to enable."
    )


def revoke_cloud_session(username: str) -> ActionResult:
    settings = get_settings()
    if integration_is_mocked(has_credentials=bool(settings.entra_client_secret)):
        logger.info("Entra ID adapter (mock): revoking all sessions for '%s'.", username)
        return ActionResult(
            success=True,
            action="revoke_cloud_session",
            target=username,
            message=f"[MOCK] All refresh tokens revoked for '{username}' (revokeSignInSessions).",
            used_mock=True,
            details={},
        )

    raise NotImplementedError(
        "Live session revocation requires Graph User.RevokeSessions.All - configure Entra "
        "credentials and set USE_MOCK_INTEGRATIONS=false to enable."
    )
