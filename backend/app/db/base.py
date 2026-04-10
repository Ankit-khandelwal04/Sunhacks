"""
SQLAlchemy declarative base.

Every model file imports ``Base`` from here so that all tables
are registered on a single metadata object.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Application-wide declarative base class."""
    pass
