"""Database session management for BTC Alpha Engine."""
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from src.common.config import get_settings
from src.common.logging import get_logger
from src.storage.models import SQLModel

logger = get_logger(__name__)

# Global engine and session factory
_engine = None
_SessionLocal = None


def get_engine():
    """Get or create the database engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        
        # Try PostgreSQL first, fall back to SQLite
        db_url = settings.db_url
        
        try:
            if db_url.startswith("sqlite"):
                # SQLite configuration
                _engine = create_engine(
                    db_url,
                    connect_args={"check_same_thread": False},
                    poolclass=StaticPool,
                    echo=False
                )
                logger.info("Using SQLite database")
            else:
                # PostgreSQL configuration
                _engine = create_engine(
                    db_url,
                    pool_size=5,
                    max_overflow=10,
                    pool_pre_ping=True,
                    echo=False
                )
                logger.info("Using PostgreSQL database")
        except Exception as e:
            logger.error(f"Failed to connect to primary database: {e}. Falling back to SQLite.")
            _engine = create_engine(
                settings.db_url_fallback,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=False
            )
            logger.info("Using SQLite fallback database")
    
    return _engine


def get_session_factory():
    """Get or create the session factory."""
    global _SessionLocal
    if _SessionLocal is None:
        engine = get_engine()
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return _SessionLocal


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Get a database session as a context manager."""
    SessionLocal = get_session_factory()
    session = SessionLocal()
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
    """Initialize the database by creating all tables."""
    engine = get_engine()
    
    # Create all tables
    SQLModel.metadata.create_all(bind=engine)
    
    logger.info("Database initialized successfully")


def close_db():
    """Close the database engine."""
    global _engine
    if _engine:
        _engine.dispose()
        _engine = None
        logger.info("Database engine closed")
