"""
Database initialisation helper.

Call ``init_db()`` at app startup to create all tables that don't yet exist
and run any lightweight schema migrations.
"""

from __future__ import annotations

from sqlalchemy import inspect, text

from app.core.logging import get_logger
from app.db.base import Base
from app.db.session import engine

# Import every model module so that Base.metadata is fully populated.
import app.models.log  # noqa: F401
import app.models.risk  # noqa: F401
import app.models.policy  # noqa: F401
import app.models.agent  # noqa: F401
import app.models.llm_log  # noqa: F401
import app.models.policy_embedding  # noqa: F401

logger = get_logger(__name__)


def _migrate_trust_score() -> None:
    """
    Add ``trust_score`` column to ``agents`` if it doesn't exist.

    This handles the case where the database was created before the
    trust-score feature was added.  ``create_all`` only creates tables
    that don't exist; it won't add columns to existing tables.
    """
    try:
        insp = inspect(engine)
        if not insp.has_table("agents"):
            return  # Table doesn't exist yet — create_all will handle it
        columns = [col["name"] for col in insp.get_columns("agents")]
        if "trust_score" not in columns:
            with engine.begin() as conn:
                conn.execute(
                    text("ALTER TABLE agents ADD COLUMN trust_score FLOAT DEFAULT 100.0")
                )
            logger.info("Migrated: added trust_score column to agents table.")
    except Exception as exc:
        logger.warning("trust_score migration skipped: %s", exc)


def _migrate_v41_tables() -> None:
    """
    Create v4.1 extension tables: llm_logs and policy_embeddings.
    
    These tables are created by Base.metadata.create_all, but this function
    logs their creation for visibility.
    """
    try:
        insp = inspect(engine)
        
        # Check if llm_logs table exists
        if not insp.has_table("llm_logs"):
            logger.info("Creating llm_logs table for LLM observability...")
        else:
            logger.info("llm_logs table already exists.")
        
        # Check if policy_embeddings table exists
        if not insp.has_table("policy_embeddings"):
            logger.info("Creating policy_embeddings table for RAG...")
        else:
            logger.info("policy_embeddings table already exists.")
            
    except Exception as exc:
        logger.warning("v4.1 table check skipped: %s", exc)


def init_db() -> None:
    """Create all tables (idempotent) and run migrations."""
    logger.info("Running Base.metadata.create_all ...")
    Base.metadata.create_all(bind=engine)
    _migrate_trust_score()
    _migrate_v41_tables()
    logger.info("Database tables are ready.")
