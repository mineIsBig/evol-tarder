"""Database session management for BTC Alpha Engine."""

from typing import Generator
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlmodel import SQLModel

from ..common.config import load_settings
from ..common.logging import get_logger

logger = get_logger(__name__)

# Load settings
settings = load_settings()

# Create engine with fallback
try:
    engine = create_engine(settings.db_url, echo=False)
    # Test connection
    with engine.connect() as conn:
        conn.execute("SELECT 1")
    logger.info(f"Connected to database: {settings.db_url}")
except Exception as e:
    logger.warning(f"Failed to connect to primary database: {e}")
    logger.info(f"Falling back to: {settings.db_url_fallback}")
    engine = create_engine(settings.db_url_fallback, echo=False)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables."""
    SQLModel.metadata.create_all(bind=engine)
    logger.info("Database tables created")


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Get database session context manager."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


def get_db() -> Session:
    """Get database session (for dependency injection)."""
    db = SessionLocal()
    try:
        return db
    finally:
        db.close()
