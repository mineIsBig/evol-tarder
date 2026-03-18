"""Database session management for BTC Alpha Engine."""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base

from src.common.config import get_settings
from src.common.logging import get_logger


logger = get_logger(__name__)

# Create declarative base
Base = declarative_base()

# Global engine and session maker
engine = None
AsyncSessionLocal = None


def get_engine():
    """Get or create the database engine."""
    global engine
    if engine is None:
        settings = get_settings()
        
        # Use async driver
        db_url = settings.db_url
        if db_url.startswith("postgresql://"):
            db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
        elif db_url.startswith("sqlite:///"):
            db_url = db_url.replace("sqlite:///", "sqlite+aiosqlite:///")
        
        engine = create_async_engine(
            db_url,
            echo=False,
            future=True,
        )
        logger.info(f"Database engine created: {db_url.split('@')[0]}@...")
    
    return engine


def get_session_maker():
    """Get or create the async session maker."""
    global AsyncSessionLocal
    if AsyncSessionLocal is None:
        engine = get_engine()
        AsyncSessionLocal = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return AsyncSessionLocal


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Get a database session as an async context manager."""
    session_maker = get_session_maker()
    async with session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Initialize the database, creating all tables."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialized successfully")


async def close_db():
    """Close the database engine."""
    global engine
    if engine is not None:
        await engine.dispose()
        engine = None
        logger.info("Database engine closed")
