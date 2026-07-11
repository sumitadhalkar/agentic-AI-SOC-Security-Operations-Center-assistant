"""
File: app/security/rate_limiter.py
Purpose: Per-client-IP rate limiting via slowapi, protecting both the API
from abuse and the (potentially metered) LLM/enterprise-integration calls
those endpoints trigger.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings

settings = get_settings()

limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.rate_limit_per_minute}/minute"])
