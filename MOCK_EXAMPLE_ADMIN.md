# Mock Example Run — Admin Account

Companion to [MOCK_EXAMPLE.md](MOCK_EXAMPLE.md), which walks the alert
pipeline using the default seeded **analyst** account. This file covers
the same platform running in the same zero-API-key mock mode
(`LLM_PROVIDER=mock`, `USE_MOCK_INTEGRATIONS=true`), but as an **admin** —
the role that can also manage users and settings, which `analyst` cannot.

No admin account is seeded automatically (see
[README.md](README.md#default-accounts--roles) for why) — the first step
below creates one deliberately.

---

## 1. Bootstrap an admin account

There's no `/auth/register` endpoint (user creation is admin-only, and the
default seed is analyst-level on purpose), so the first admin has to be
created directly against the database once, from the `backend/` directory:

```bash
cd backend
python -c "
from app.database.session import SessionLocal
from app.auth.password import hash_password
from app.models.user import User, UserRole

db = SessionLocal()
db.add(User(
    email='soc.admin@techcorp.local',
    full_name='TechCorp SOC Admin',
    hashed_password=hash_password('ChangeMeAdmin123!'),
    role=UserRole.ADMIN,
))
db.commit()
db.close()
print('admin created')
"
```

```
admin created
```

## 2. Log in as admin

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"soc.admin@techcorp.local","password":"ChangeMeAdmin123!"}'
```

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 2,
    "email": "soc.admin@techcorp.local",
    "full_name": "TechCorp SOC Admin",
    "role": "admin",
    "is_active": true
  }
}
```

## 3. Confirm the elevated permission set

```bash
TOKEN="<access_token from step 2>"

curl -s http://localhost:8000/api/v1/users/me/permissions -H "Authorization: Bearer $TOKEN"
```

```json
{
  "role": "admin",
  "permissions": [
    "approve_actions",
    "manage_settings",
    "manage_users",
    "trigger_investigation",
    "view_alerts",
    "view_audit_logs",
    "view_incidents"
  ]
}
```

The same call against the seeded analyst token (from
[MOCK_EXAMPLE.md](MOCK_EXAMPLE.md)) returns everything except
`manage_settings` and `manage_users` — the only two permissions that are
actually admin-exclusive.

## 4. List all users (admin-only)

```bash
curl -s http://localhost:8000/api/v1/users -H "Authorization: Bearer $TOKEN"
```

```json
[
  {
    "id": 2,
    "email": "soc.admin@techcorp.local",
    "full_name": "TechCorp SOC Admin",
    "role": "admin",
    "is_active": true,
    "created_at": "2026-07-11T09:30:11Z"
  },
  {
    "id": 1,
    "email": "analyst@techcorp.local",
    "full_name": "TechCorp SOC Analyst",
    "role": "analyst",
    "is_active": true,
    "created_at": "2026-07-11T09:14:00Z"
  }
]
```

The same request with the analyst token instead:

```json
{"detail": "Role 'analyst' is not permitted to perform this action."}
```

(HTTP 403 — this is `require_role(UserRole.ADMIN)` in
`app/api/v1/endpoints/users.py` rejecting anyone who isn't admin.)

## 5. Create a new viewer account

```bash
curl -s -X POST http://localhost:8000/api/v1/users \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"email":"new.viewer@techcorp.local","full_name":"Read-Only Auditor","password":"ViewerPass123!","role":"viewer"}'
```

```json
{
  "id": 3,
  "email": "new.viewer@techcorp.local",
  "full_name": "Read-Only Auditor",
  "role": "viewer",
  "is_active": true,
  "created_at": "2026-07-11T09:41:07Z"
}
```

```
INFO  audit: actor=soc.admin@techcorp.local action=create_user resource=user:3 details={'created_role': 'viewer'}
```

## 6. Deactivate an account

```bash
curl -s -X PATCH http://localhost:8000/api/v1/users/3/deactivate -H "Authorization: Bearer $TOKEN"
```

```json
{
  "id": 3,
  "email": "new.viewer@techcorp.local",
  "full_name": "Read-Only Auditor",
  "role": "viewer",
  "is_active": false,
  "created_at": "2026-07-11T09:41:07Z"
}
```

```
INFO  audit: actor=soc.admin@techcorp.local action=deactivate_user resource=user:3
```

## 7. Everything the analyst could do still works for admin

`admin` is a superset of `analyst` (see `app/security/rbac.py`), so the
entire alert-ingestion → explainability-trace → approval-queue → dispatch
walkthrough in [MOCK_EXAMPLE.md](MOCK_EXAMPLE.md) runs identically with the
admin token — nothing about the agent pipeline or approval flow changes
based on role, only who's allowed to manage *other accounts*.

```bash
curl -s http://localhost:8000/api/v1/audit-logs -H "Authorization: Bearer $TOKEN"
```

```json
[
  {"actor": "soc.admin@techcorp.local", "action": "login", "resource_type": "user", "resource_id": 2},
  {"actor": "soc.admin@techcorp.local", "action": "create_user", "resource_type": "user", "resource_id": 3},
  {"actor": "soc.admin@techcorp.local", "action": "deactivate_user", "resource_type": "user", "resource_id": 3}
]
```
