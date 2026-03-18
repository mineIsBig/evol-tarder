"""Database session management for BTC Alpha Engine."""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

from src.common.config import get_settings


Base = declarative_base()

# Create engine
settings = get_settings()
engine = create_async_engine(
    settings.db_url,
    echo=False,  # Set to True for SQL debugging
    pool_pre_ping=True,
    pool_recycle=3600,
)

# Create session factory
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Initialize database."""
    # Import all models to ensure they are registered
    from src.storage.models import (
        Instrument, PriceBars1h, CgFunding1h, CgOi1h, CgLiquidations1h,
        CgLongShort1h, CgTakerFlow1h, FeatureStore1h, Labels1h, Regimes1h,
        ModelRegistry, WalkForwardRuns, ModelLiveScores, AccountSnapshots,
        DayState, Signal, Order, Fill, Position
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Close database connection."""
    await engine.dispose()
