"""Database session management for BTC Alpha Engine."""
from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from src.common.config import get_settings
from src.common.logging import get_logger
from src.storage.models import SQLModel


logger = get_logger(__name__)

# Global engine and session factory
_engine = None
_session_factory = None


def get_engine():
    """Get or create the database engine."""
    global _engine
    
    if _engine is None:
        settings = get_settings()
        
        try:
            # Try to connect to PostgreSQL first
            _engine = create_engine(
                settings.db_url,
                echo=False,
                pool_pre_ping=True,
                pool_recycle=3600,
            )
            logger.info("Connected to PostgreSQL database")
        except Exception as e:
            # Fallback to SQLite
            logger.warning(f"Failed to connect to PostgreSQL, using SQLite: {e}")
            _engine = create_engine(
                settings.db_url_fallback,
                echo=False,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
            )
            logger.info("Connected to SQLite database")
    
    return _engine


def init_db():
    """Initialize the database, creating all tables."""
    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    logger.info("Database initialized successfully")


def get_session_factory() -> sessionmaker:
    """Get or create the session factory."""
    global _session_factory
    
    if _session_factory is None:
        engine = get_engine()
        _session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    return _session_factory


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Get a database session as a context manager."""
    factory = get_session_factory()
    session = factory()
    
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Database session error: {e}")
        raise
    finally:
        session.close()


def close_db():
    """Close the database engine."""
    global _engine, _session_factory
    
    if _session_factory:
        _session_factory = None
    
    if _engine:
        _engine.dispose()
        _engine = None
        logger.info("Database connection closed")