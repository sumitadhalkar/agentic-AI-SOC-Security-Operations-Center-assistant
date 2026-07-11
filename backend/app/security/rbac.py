"""
File: app/security/rbac.py
Purpose: Central permission matrix. app/auth/deps.py enforces role checks
at the endpoint boundary; this module is the single source of truth for
*which* roles can do *what*, so both the API layer and the UI (via the
/users/me/permissions endpoint) read from the same definition.
"""
from app.models.user import UserRole

PERMISSIONS = {
    UserRole.ADMIN: {
        "view_alerts", "view_incidents", "approve_actions", "manage_users",
        "view_audit_logs", "manage_settings", "trigger_investigation",
    },
    UserRole.ANALYST: {
        "view_alerts", "view_incidents", "approve_actions",
        "view_audit_logs", "trigger_investigation",
    },
    UserRole.VIEWER: {
        "view_alerts", "view_incidents",
    },
}


def has_permission(role: UserRole, permission: str) -> bool:
    return permission in PERMISSIONS.get(role, set())


def permissions_for_role(role: UserRole) -> list[str]:
    return sorted(PERMISSIONS.get(role, set()))
