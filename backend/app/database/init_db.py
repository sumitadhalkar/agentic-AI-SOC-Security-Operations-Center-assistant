"""
File: app/database/init_db.py
Purpose: Creates all tables (idempotent) and seeds a default analyst account
so the platform is usable immediately after `docker compose up` without a
manual bootstrap step. Seeded as ANALYST rather than ADMIN so the
out-of-the-box account can triage/investigate/approve but cannot manage
users or settings - a full admin account is something an operator should
create deliberately, not get for free from a fresh checkout. Change the
seeded password immediately in any non-local environment.
"""
from app.auth.password import hash_password
from app.core.logging_config import get_logger
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.models.user import User, UserRole

logger = get_logger(__name__)

_SEED_ANALYST_EMAIL = "analyst@techcorp.local"
_SEED_ANALYST_PASSWORD = "ChangeMe123!"


def create_all_tables() -> None:
    import app.models  # noqa: F401 - ensures every model is registered on Base.metadata

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables ensured (create_all).")


def seed_default_analyst() -> None:
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == _SEED_ANALYST_EMAIL).first():
            return
        analyst = User(
            email=_SEED_ANALYST_EMAIL,
            full_name="TechCorp SOC Analyst",
            hashed_password=hash_password(_SEED_ANALYST_PASSWORD),
            role=UserRole.ANALYST,
        )
        db.add(analyst)
        db.commit()
        logger.warning(
            "Seeded default analyst account %s with password '%s' - change this immediately "
            "outside of local development.", _SEED_ANALYST_EMAIL, _SEED_ANALYST_PASSWORD,
        )
    finally:
        db.close()


def init_db() -> None:
    create_all_tables()
    seed_default_analyst()
