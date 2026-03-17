# src/storage/session.py
"""Database session management for BTC Alpha Engine."""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from src.common.config import get_settings
from src.common.logging import get_logger
from src.storage.models import Base

logger = get_logger(__name__)


class DatabaseSessionManager:
    """Manages database sessions and connections."""
    
    def __init__(self):
        self.settings = get_settings()
        self.engine = None
        self.async_session_maker = None
        self._initialized = False
    
    def initialize(self):
        """Initialize the database engine and session maker."""
        if self._initialized:
            return
        
        db_url = self.settings.db_url
        
        # Convert to async URL if needed
        if db_url.startswith("postgresql://"):
            db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
        elif db_url.startswith("sqlite:///"):
            db_url = db_url.replace("sqlite:///", "sqlite+aiosqlite:///")
        
        logger.info(f"Initializing database connection")
        
        try:
            self.engine = create_async_engine(
                db_url,
                echo=False,
                poolclass=NullPool,  # Use NullPool for serverless environments
                future=True
            )
            
            self.async_session_maker = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autocommit=False,
                autoflush=False
            )
            
            self._initialized = True
            logger.info("Database session manager initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {str(e)}")
            # Try fallback URL
            if self.settings.db_url_fallback:
                logger.info("Trying fallback database URL")
                db_url = self.settings.db_url_fallback
                if db_url.startswith("sqlite:///"):
                    db_url = db_url.replace("sqlite:///", "sqlite+aiosqlite:///")
                
                self.engine = create_async_engine(
                    db_url,
                    echo=False,
                    poolclass=NullPool,
                    future=True
                )
                
                self.async_session_maker = async_sessionmaker(
                    self.engine,
                    class_=AsyncSession,
                    expire_on_commit=False,
                    autocommit=False,
                    autoflush=False
                )
                
                self._initialized = True
                logger.info("Database session manager initialized with fallback URL")
    
    async def create_tables(self):
        """Create all database tables."""
        if not self._initialized:
            self.initialize()
        
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        logger.info("Database tables created successfully")
    
    async def drop_tables(self):
        """Drop all database tables."""
        if not self._initialized:
            self.initialize()
        
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        
        logger.info("Database tables dropped successfully")
    
    async def close(self):
        """Close the database engine."""
        if self.engine:
            await self.engine.dispose()
            self._initialized = False
            logger.info("Database engine closed")
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get a database session as an async context manager."""
        if not self._initialized:
            self.initialize()
        
        async with self.async_session_maker() as session:
            try:
                yield session
                await session.commit()
            except Exception as e:
                await session.rollback()
                logger.error(f"Session error: {str(e)}")
                raise
            finally:
                await session.close()


# Global session manager instance
_session_manager = DatabaseSessionManager()


def get_session_manager() -> DatabaseSessionManager:
    """Get the global session manager instance."""
    return _session_manager


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get a database session as an async context manager."""
    async with _session_manager.get_session() as session:
        yield session


async def init_db():
    """Initialize the database (create tables)."""
    manager = get_session_manager()
    manager.initialize()
    await manager.create_tables()


async def close_db():
    """Close the database connection."""
    manager = get_session_manager()
    await manager.close()