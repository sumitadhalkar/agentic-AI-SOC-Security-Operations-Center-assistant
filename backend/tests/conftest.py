"""
File: tests/conftest.py
Purpose: Test environment setup. Environment variables are pinned to a
throwaway SQLite database, the mock LLM, and mock integrations BEFORE any
`app.*` module is imported, so tests never require Postgres, a Gemini API
key, or any enterprise credential. Run with `pytest` from the `backend/`
directory.
"""
import os
import tempfile
from pathlib import Path

_TEST_TMP_DIR = Path(tempfile.mkdtemp(prefix="techcorp_soc_test_"))
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(_TEST_TMP_DIR / 'test.db').as_posix()}")
os.environ.setdefault("LLM_PROVIDER", "mock")
os.environ.setdefault("USE_MOCK_INTEGRATIONS", "true")
os.environ.setdefault("CHROMA_PERSIST_DIR", (_TEST_TMP_DIR / "chroma_data").as_posix())
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-not-for-production-use")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database.init_db import _SEED_ANALYST_EMAIL, _SEED_ANALYST_PASSWORD  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def analyst_token(client) -> str:
    response = client.post(
        "/api/v1/auth/login", json={"email": _SEED_ANALYST_EMAIL, "password": _SEED_ANALYST_PASSWORD}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture()
def auth_headers(analyst_token: str) -> dict:
    return {"Authorization": f"Bearer {analyst_token}"}
