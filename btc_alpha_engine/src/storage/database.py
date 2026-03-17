from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlmodel import SQLModel
from typing import Generator
import os

from src.storage.models import (
    Instrument, PriceBar, CGFunding, CGOpenInterest, CGLiquidations,
    CGLongShortRatio, CGTakerFlow, FeatureStore, Label, Regime,
    ModelRegistry, WalkForwardRun, ModelLiveScore, AccountSnapshot,
    DayState, Signal, Order, Fill, Position
)


def get_database_url() -> str:
    """Get database URL from environment with fallback to SQLite."""
    url = os.getenv("DB_URL", "")
    if url:
        return url
    return os.getenv("DB_URL_FALLBACK", "sqlite:///btc_alpha.db")


def create_db_engine():
    """Create SQLAlchemy engine."""
    url = get_database_url()
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url)


def init_db():
    """Initialize database tables."""
    engine = create_db_engine()
    SQLModel.metadata.create_all(engine)
    return engine


def get_session() -> Generator[Session, None, None]:
    """Get database session as generator for dependency injection."""
    engine = create_db_engine()
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def get_session_maker():
    """Get session maker for creating sessions."""
    engine = create_db_engine()
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)
