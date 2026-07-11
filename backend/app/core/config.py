"""
File: app/core/config.py
Purpose: Centralized, typed application configuration loaded from environment
variables / .env. Every other module reads settings from here instead of
calling os.environ directly, so config stays auditable in one place.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    environment: str = "development"
    debug: bool = True

    # Database
    database_url: str = "postgresql+psycopg2://soc_user:soc_password@localhost:5432/techcorp_soc"

    # Auth
    jwt_secret_key: str = "insecure-dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # LLM
    llm_provider: str = "mock"  # "gemini" or "mock"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-pro"
    gemini_embedding_model: str = "text-embedding-004"

    # RAG / Vector store
    chroma_persist_dir: str = "./chroma_data"
    chroma_collection: str = "soc_knowledge_base"

    # Enterprise integrations
    use_mock_integrations: bool = True
    virustotal_api_key: str = ""
    abuseipdb_api_key: str = ""
    otx_api_key: str = ""
    nvd_api_key: str = ""
    ms_sentinel_workspace_id: str = ""
    ms_sentinel_client_secret: str = ""
    crowdstrike_client_id: str = ""
    crowdstrike_client_secret: str = ""
    entra_tenant_id: str = ""
    entra_client_id: str = ""
    entra_client_secret: str = ""

    # API / Security
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    rate_limit_per_minute: int = 60

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def llm_is_live(self) -> bool:
        """True only if we have a real provider configured with a key."""
        return self.llm_provider == "gemini" and bool(self.gemini_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
