"""
File: app/database/init_db.py
Purpose: Creates all tables (idempotent) and seeds a default admin account
so the platform is usable immediately after `docker compose up` without a
manual bootstrap step. Change the seeded password immediately in any
non-local environment.
"""
from app.auth.password import hash_password
from app.core.logging_config import get_logger
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.models.user import User, UserRole

logger = get_logger(__name__)

_SEED_ADMIN_EMAIL = "admin@techcorp.local"
_SEED_ADMIN_PASSWORD = "ChangeMe123!"


def create_all_tables() -> None:
    import app.models  # noqa: F401 - ensures every model is registered on Base.metadata

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables ensured (create_all).")


def seed_default_admin() -> None:
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == _SEED_ADMIN_EMAIL).first():
            return
        admin = User(
            email=_SEED_ADMIN_EMAIL,
            full_name="TechCorp SOC Admin",
            hashed_password=hash_password(_SEED_ADMIN_PASSWORD),
            role=UserRole.ADMIN,
        )
        db.add(admin)
        db.commit()
        logger.warning(
            "Seeded default admin account %s with password '%s' - change this immediately "
            "outside of local development.", _SEED_ADMIN_EMAIL, _SEED_ADMIN_PASSWORD,
        )
    finally:
        db.close()


def init_db() -> None:
    create_all_tables()
    seed_default_admin()
