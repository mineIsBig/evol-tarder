"""Database session management for BTC Alpha Engine."""
from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from src.common.config import get_settings
from src.common.logging import get_logger
from src.storage.models import Base

logger = get_logger(__name__)


class DatabaseManager:
    """Manages database connections and sessions."""
    
    _instance: Optional["DatabaseManager"] = None
    _engine = None
    _session_factory = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._engine is None:
            self._initialize_engine()
    
    def _initialize_engine(self) -> None:
        """Initialize the database engine."""
        settings = get_settings()
        
        # Try primary URL first, fallback to SQLite if needed
        db_url = settings.db_url
        
        try:
            if db_url.startswith("sqlite"):
                # SQLite-specific configuration
                self._engine = create_engine(
                    db_url,
                    connect_args={"check_same_thread": False},
                    poolclass=StaticPool,
                    echo=False
                )
            else:
                # PostgreSQL configuration
                self._engine = create_engine(
                    db_url,
                    pool_size=5,
                    max_overflow=10,
                    pool_timeout=30,
                    pool_recycle=1800,
                    echo=False
                )
            
            # Test connection
            with self._engine.connect() as conn:
                conn.execute("SELECT 1")
            
            logger.info(f"Database engine initialized: {db_url.split('@')[0].split('://')[0]}://***")
            
        except Exception as e:
            logger.error(f"Failed to connect to primary database: {e}")
            logger.info("Falling back to SQLite")
            
            # Fallback to SQLite
            db_url = settings.db_url_fallback
            self._engine = create_engine(
                db_url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=False
            )
        
        # Create session factory
        self._session_factory = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self._engine
        )
    
    def create_tables(self) -> None:
        """Create all database tables."""
        if self._engine is None:
            raise RuntimeError("Database engine not initialized")
        
        Base.metadata.create_all(self._engine)
        logger.info("Database tables created")
    
    def drop_tables(self) -> None:
        """Drop all database tables (use with caution)."""
        if self._engine is None:
            raise RuntimeError("Database engine not initialized")
        
        Base.metadata.drop_all(self._engine)
        logger.warning("Database tables dropped")
    
    def get_session(self) -> Session:
        """Get a new database session.
        
        Returns:
            SQLAlchemy Session object
        """
        if self._session_factory is None:
            raise RuntimeError("Database session factory not initialized")
        
        return self._session_factory()
    
    @contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Provide a transactional scope around a series of operations.
    
    Usage:
        with session_scope() as session:
            session.add(some_object)
    
    Yields:
        SQLAlchemy Session object
    """
    db_manager = DatabaseManager()
    session = db_manager.get_session()
    
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Session rollback due to error: {e}")
        raise
    finally:
        session.close()


def get_db_session() -> Session:
    """Get a database session (for dependency injection).
    
    Returns:
        SQLAlchemy Session object
    """
    db_manager = DatabaseManager()
    return db_manager.get_session()


def init_database() -> None:
    """Initialize the database (create tables)."""
    db_manager = DatabaseManager()
    db_manager.create_tables()


def reset_database() -> None:
    """Reset the database (drop and recreate tables)."""
    db_manager = DatabaseManager()
    db_manager.drop_tables()
    db_manager.create_tables()
