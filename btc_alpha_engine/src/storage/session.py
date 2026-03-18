#!/usr/bin/env python3
"""Database session management for BTC Alpha Engine."""
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from src.common.config import get_settings
from src.common.log_config import get_logger
from src.storage.models import Base

logger = get_logger(__name__)

# Global engine and session factory
_engine = None
_SessionLocal = None


def get_engine():
    """Get or create database engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        try:
            _engine = create_engine(
                settings.db_url,
                echo=False,
                pool_pre_ping=True,
                pool_recycle=3600
            )
            logger.info(f"Database engine created: {settings.db_url.split('@')[-1] if '@' in settings.db_url else 'sqlite'}"
)
        except Exception as e:
            logger.error(f"Failed to create database engine: {e}")
            # Fallback to SQLite
            _engine = create_engine(
                settings.db_url_fallback,
                echo=False
            )
            logger.info("Using fallback SQLite database")
    
    return _engine


def get_session_factory():
    """Get or create session factory."""
    global _SessionLocal
    if _SessionLocal is None:
        engine = get_engine()
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    return _SessionLocal


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Get database session as context manager."""
    session_factory = get_session_factory()
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Database session error: {e}")
        raise
    finally:
        session.close()


def init_db():
    """Initialize database tables."""
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized")


def drop_db():
    """Drop all database tables."""
    engine = get_engine()
    Base.metadata.drop_all(bind=engine)
    logger.info("Database tables dropped")


if __name__ == "__main__":
    # Test database connection
    init_db()
    logger.info("Database initialized successfully")
