"""Database session management for BTC Alpha Engine."""
from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker

from src.common.config import get_settings
from src.common.logging import get_logger

logger = get_logger(__name__)

# Create base class for models
Base = declarative_base()


def get_engine(db_url: Optional[str] = None):
    """Create database engine.
    
    Args:
        db_url: Database URL. If None, uses settings.
        
    Returns:
        SQLAlchemy engine
    """
    settings = get_settings()
    url = db_url or settings.db_url
    
    # Configure engine with appropriate settings
    engine_kwargs = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }
    
    # SQLite specific settings
    if url.startswith("sqlite"):
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    
    engine = create_engine(url, **engine_kwargs)
    
    # Log connection events
    @event.listens_for(engine, "connect")
    def on_connect(dbapi_conn, connection_record):
        logger.debug("Database connection established")
    
    @event.listens_for(engine, "checkout")
    def on_checkout(dbapi_conn, connection_record, connection_proxy):
        logger.debug("Database connection checked out")
    
    return engine


def get_session_factory(engine=None):
    """Get session factory.
    
    Args:
        engine: SQLAlchemy engine. If None, creates new engine.
        
    Returns:
        Session maker
    """
    if engine is None:
        engine = get_engine()
    
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Get database session context manager.
    
    Yields:
        SQLAlchemy session
    """
    SessionLocal = get_session_factory()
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


def init_database(db_url: Optional[str] = None):
    """Initialize database by creating all tables.
    
    Args:
        db_url: Database URL. If None, uses settings.
    """
    from src.storage.models import Base
    
    engine = get_engine(db_url)
    
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")


def drop_database(db_url: Optional[str] = None):
    """Drop all database tables.
    
    Args:
        db_url: Database URL. If None, uses settings.
    """
    from src.storage.models import Base
    
    engine = get_engine(db_url)
    
    logger.warning("Dropping all database tables...")
    Base.metadata.drop_all(bind=engine)
    logger.warning("Database tables dropped")
