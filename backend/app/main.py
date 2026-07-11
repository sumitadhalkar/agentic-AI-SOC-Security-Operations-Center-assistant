"""
File: app/main.py
Purpose: FastAPI application entry point. Wires together CORS, rate
limiting, global exception handling, the /api/v1 router, and startup
tasks (DB table creation, admin seeding, RAG knowledge base ingestion).

Run with: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging, get_logger
from app.database.init_db import init_db
from app.rag.ingest_knowledge import ingest_all
from app.security.rate_limiter import limiter

settings = get_settings()
configure_logging(debug=settings.debug)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting TechCorp AI SOC platform (environment=%s, llm_provider=%s, live_llm=%s)",
                settings.environment, settings.llm_provider, settings.llm_is_live)
    init_db()
    try:
        ingest_all()
    except Exception as exc:  # noqa: BLE001 - RAG ingestion must never block API startup
        logger.error("Knowledge base ingestion failed at startup: %s", exc)
    yield
    logger.info("Shutting down TechCorp AI SOC platform.")


app = FastAPI(
    title="TechCorp AI SOC Platform",
    description="Agentic AI SOC Assistant with Human-in-the-Loop approval.",
    version="0.1.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router)


@app.get("/health", tags=["health"])
def health_check() -> dict:
    return {"status": "ok", "environment": settings.environment, "llm_provider": settings.llm_provider}
