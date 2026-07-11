"""
File: app/database/base.py
Purpose: Declarative base class every SQLAlchemy model inherits from.
"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
