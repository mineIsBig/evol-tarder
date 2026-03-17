from contextlib import asynccontextmanager
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel
from src.common.config import load_settings
from src.common.logging import get_logger

logger = get_logger(__name__)

settings = load_settings()

# Create engine
engine = None
async_session_maker = None


def init_engine():
    global engine, async_session_maker
    
    try:
        # Try PostgreSQL first
        engine = create_async_engine(
            settings.database.url,
            echo=False,
            future=True,
        )
        async_session_maker = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
        logger.info("Database engine initialized with PostgreSQL")
    except Exception as e:
        logger.warning(f"Failed to connect to PostgreSQL: {e}, falling back to SQLite")
        # Fallback to SQLite
        engine = create_async_engine(
            settings.database.url_fallback,
            echo=False,
            future=True,
        )
        async_session_maker = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
        logger.info("Database engine initialized with SQLite")


def get_engine():
    global engine
    if engine is None:
        init_engine()
    return engine


def get_session_maker():
    global async_session_maker
    if async_session_maker is None:
        init_engine()
    return async_session_maker


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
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


async def create_tables():
    """Create all tables in the database."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    logger.info("Database tables created")


async def drop_tables():
    """Drop all tables in the database."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    logger.info("Database tables dropped")
