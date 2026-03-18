"""Database session management for BTC Alpha Engine."""
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.common.config import get_settings
from src.common.logging import get_logger
from src.storage.models import Base

logger = get_logger(__name__)

# Global engine and session factory
engine = None
SessionLocal = None


def init_db(database_url: str = None) -> None:
    """Initialize database connection and create tables.
    
    Args:
        database_url: Database URL (defaults to settings)
    """
    global engine, SessionLocal
    
    settings = get_settings()
    
    if database_url is None:
        database_url = settings.db_url
    
    logger.info("Initializing database", url=database_url.split("@")[-1] if "@" in database_url else database_url)
    
    # Create engine with appropriate settings
    engine = create_engine(
        database_url,
        echo=False,
        pool_pre_ping=True,
        pool_recycle=3600,
    )
    
    # Create session factory
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    logger.info("Database initialized successfully")


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Get database session as context manager.
    
    Yields:
        SQLAlchemy session
    """
    global SessionLocal
    
    if SessionLocal is None:
        init_db()
    
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error("Database session error", error=str(e))
        raise
    finally:
        session.close()


def get_db() -> Session:
    """Get database session (for FastAPI dependency injection).
    
    Returns:
        SQLAlchemy session
    """
    global SessionLocal
    
    if SessionLocal is None:
        init_db()
    
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()