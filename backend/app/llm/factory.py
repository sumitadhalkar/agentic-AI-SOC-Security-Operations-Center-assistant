"""
File: app/llm/factory.py
Purpose: Single place that decides which LLMClient implementation to hand
out, based on settings. Everything else (agents, RAG ingestion) calls
`get_llm_client()` and never instantiates a provider client directly.
"""
from functools import lru_cache

from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.llm.base import LLMClient
from app.llm.mock_client import MockLLMClient

logger = get_logger(__name__)


@lru_cache
def get_llm_client() -> LLMClient:
    settings = get_settings()
    if settings.llm_is_live:
        from app.llm.gemini_client import GeminiClient  # imported lazily: optional dependency

        logger.info("Using GeminiClient (model=%s) as the live LLM provider.", settings.gemini_model)
        return GeminiClient()

    logger.info("GEMINI_API_KEY not set or LLM_PROVIDER=mock - using MockLLMClient (no cost, no key required).")
    return MockLLMClient()
