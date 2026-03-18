"""Database session management for BTC Alpha Engine."""
from contextlib import contextmanager
from typing import Generator, Optional
import os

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
        """Initialize database engine."""
        settings = get_settings()
        db_url = settings.db_url
        
        # Handle SQLite specially for development
        if db_url.startswith("sqlite"):
            self._engine = create_engine(
                db_url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=False
            )
            logger.info("Initialized SQLite database engine")
        else:
            # PostgreSQL or other production database
            self._engine = create_engine(
                db_url,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
                echo=False
            )
            logger.info("Initialized PostgreSQL database engine")
        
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
        
        Base.metadata.create_all(bind=self._engine)
        logger.info("Created all database tables")
    
    def drop_tables(self) -> None:
        """Drop all database tables (use with caution!)."""
        if self._engine is None:
            raise RuntimeError("Database engine not initialized")
        
        Base.metadata.drop_all(bind=self._engine)
        logger.warning("Dropped all database tables")
    
    def get_session(self) -> Session:
        """Get a new database session."""
        if self._session_factory is None:
            raise RuntimeError("Database session factory not initialized")
        return self._session_factory()
    
    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional scope around a series of operations.
        
        Usage:
            with db_manager.session_scope() as session:
                session.add(some_object)
        """
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database transaction failed: {str(e)}")
            raise
        finally:
            session.close()
    
    def close(self) -> None:
        """Close database connections."""
        if self._engine:
            self._engine.dispose()
            logger.info("Database connections closed")


# Global database manager instance
db_manager = DatabaseManager()


def get_db_session() -> Session:
    """Get a database session.
    
    Returns:
        SQLAlchemy session
    """
    return db_manager.get_session()


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Get a database session with automatic cleanup.
    
    Usage:
        with get_session() as session:
            result = session.query(Model).all()
    """
    with db_manager.session_scope() as session:
        yield session


def init_database() -> None:
    """Initialize database (create tables)."""
    db_manager.create_tables()


def reset_database() -> None:
    """Reset database (drop and recreate tables)."""
    db_manager.drop_tables()
    db_manager.create_tables()


def check_connection() -> bool:
    """Check if database connection is working.
    
    Returns:
        True if connection is working, False otherwise
    """
    try:
        with get_session() as session:
            session.execute("SELECT 1")
        return True
    except Exception as e:
        logger.error(f"Database connection check failed: {str(e)}")
        return False


class AsyncDatabaseSession:
    """Async database session wrapper (for future async support)."""
    
    def __init__(self):
        self.db_manager = db_manager
    
    async def __aenter__(self):
        self.session = self.db_manager.get_session()
        return self.session
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.session.rollback()
        else:
            self.session.commit()
        self.session.close()


# Convenience function for scripts
def bootstrap_database() -> None:
    """Bootstrap the database (create tables and initial data)."""
    logger.info("Bootstrapping database...")
    
    # Create tables
    init_database()
    
    # Add initial instrument data
    with get_session() as session:
        from src.storage.models import Instrument
        
        # Check if BTC already exists
        existing = session.query(Instrument).filter_by(symbol="BTC").first()
        if not existing:
            btc = Instrument(
                symbol="BTC",
                base_currency="BTC",
                quote_currency="USD",
                exchange="Hyperliquid",
                tick_size=0.1,
                lot_size=0.001,
                min_order_size=0.001,
                max_leverage=10.0,
                is_active=True
            )
            session.add(btc)
            logger.info("Added BTC instrument to database")
        else:
            logger.info("BTC instrument already exists")
    
    logger.info("Database bootstrap complete")