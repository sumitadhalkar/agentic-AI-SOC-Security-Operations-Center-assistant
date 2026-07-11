"""
File: app/api/v1/router.py
Purpose: Aggregates every endpoint router under a single /api/v1 prefix.
"""
from fastapi import APIRouter

from app.api.v1.endpoints import agents, alerts, analytics, approvals, audit, auth, incidents, knowledge, users

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(alerts.router)
api_router.include_router(incidents.router)
api_router.include_router(approvals.router)
api_router.include_router(agents.router)
api_router.include_router(audit.router)
api_router.include_router(analytics.router)
api_router.include_router(knowledge.router)
