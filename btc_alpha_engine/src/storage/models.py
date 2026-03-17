"""SQLAlchemy models for BTC Alpha Engine."""

from typing import Optional
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, Index
)
from sqlalchemy.orm import relationship
from sqlmodel import SQLModel, Field, Relationship
from typing import List


class Instrument(SQLModel, table=True):
    """Trading instrument."""
    __tablename__ = "instruments"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    symbol: str = Field(index=True, max_length=20)
    base_currency: str = Field(max_length=10)
    exchange: str = Field(max_length=50)
    tick_size: float
    lot_size: float
    min_order_size: float
    max_leverage: float
    contract_type: str = Field(max_length=20)
    margin_asset: str = Field(max_length=10)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    price_bars: List["PriceBar1h"] = Relationship(back_populates="instrument")
    funding_data: List["CGFunding1h"] = Relationship(back_populates="instrument")
    oi_data: List["CGOI1h"] = Relationship(back_populates="instrument")
    liquidation_data: List["CGLiquidations1h"] = Relationship(back_populates="instrument")
    long_short_data: List["CGLongShort1h"] = Relationship(back_populates="instrument")
    taker_flow_data: List["CGTakerFlow1h"] = Relationship(back_populates="instrument")


class PriceBar1h(SQLModel, table=True):
    """1-hour price bars."""
    __tablename__ = "price_bars_1h"
    __table_args__ = (
        Index("ix_price_bars_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instruments.id")
    timestamp: datetime = Field(index=True)
    open: float
    high: float
    low: float
    close: float
    volume: float
    
    # Relationships
    instrument: Instrument = Relationship(back_populates="price_bars")


class CGFunding1h(SQLModel, table=True):
    """CoinGlass funding rate data (1h)."""
    __tablename__ = "cg_funding_1h"
    __table_args__ = (
        Index("ix_cg_funding_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instruments.id")
    timestamp: datetime = Field(index=True)
    rate: float  # funding rate
    
    # Relationships
    instrument: Instrument = Relationship(back_populates="funding_data")


class CGOI1h(SQLModel, table=True):
    """CoinGlass open interest data (1h)."""
    __tablename__ = "cg_oi_1h"
    __table_args__ = (
        Index("ix_cg_oi_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instruments.id")
    timestamp: datetime = Field(index=True)
    open_interest: float
    
    # Relationships
    instrument: Instrument = Relationship(back_populates="oi_data")


class CGLiquidations1h(SQLModel, table=True):
    """CoinGlass liquidation data (1h)."""
    __tablename__ = "cg_liquidations_1h"
    __table_args__ = (
        Index("ix_cg_liquidations_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instruments.id")
    timestamp: datetime = Field(index=True)
    long_liquidations: float
    short_liquidations: float
    long_liquidation_value: float
    short_liquidation_value: float
    
    # Relationships
    instrument: Instrument = Relationship(back_populates="liquidation_data")


class CGLongShort1h(SQLModel, table=True):
    """CoinGlass long/short ratio data (1h)."""
    __tablename__ = "cg_long_short_1h"
    __table_args__ = (
        Index("ix_cg_long_short_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instruments.id")
    timestamp: datetime = Field(index=True)
    long_ratio: float
    short_ratio: float
    
    # Relationships
    instrument: Instrument = Relationship(back_populates="long_short_data")


class CGTakerFlow1h(SQLModel, table=True):
    """CoinGlass taker buy/sell flow data (1h)."""
    __tablename__ = "cg_taker_flow_1h"
    __table_args__ = (
        Index("ix_cg_taker_flow_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instruments.id")
    timestamp: datetime = Field(index=True)
    buy_volume: float
    sell_volume: float
    buy_ratio: float
    
    # Relationships
    instrument: Instrument = Relationship(back_populates="taker_flow_data")


class FeatureStore1h(SQLModel, table=True):
    """Feature store (1h)."""
    __tablename__ = "feature_store_1h"
    __table_args__ = (
        Index("ix_feature_store_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instruments.id")
    timestamp: datetime = Field(index=True)
    features: str = Field(sa_column=Column(Text))  # JSON serialized features
    

class Labels1h(SQLModel, table=True):
    """Labels for different horizons (1h)."""
    __tablename__ = "labels_1h"
    __table_args__ = (
        Index("ix_labels_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instruments.id")
    timestamp: datetime = Field(index=True)
    horizon_1h: float = Field(default=0.0)
    horizon_4h: float = Field(default=0.0)
    horizon_8h: float = Field(default=0.0)
    horizon_12h: float = Field(default=0.0)
    horizon_24h: float = Field(default=0.0)
    side_1h: int = Field(default=0)  # -1, 0, 1
    side_4h: int = Field(default=0)
    side_8h: int = Field(default=0)
    side_12h: int = Field(default=0)
    side_24h: int = Field(default=0)
    mfe: float = Field(default=0.0)  # Maximum favorable excursion
    mae: float = Field(default=0.0)  # Maximum adverse excursion


class Regimes1h(SQLModel, table=True):
    """Market regime classification (1h)."""
    __tablename__ = "regimes_1h"
    __table_args__ = (
        Index("ix_regimes_1h_instrument_timestamp", "instrument_id", "timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    instrument_id: int = Field(foreign_key="instruments.id")
    timestamp: datetime = Field(index=True)
    regime: str = Field(max_length=20)  # trend_up, trend_down, mean_revert, etc.
    confidence: float


class ModelRegistry(SQLModel, table=True):
    """Model registry for tracking trained models."""
    __tablename__ = "model_registry"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    model_id: str = Field(index=True, max_length=100)
    model_type: str = Field(max_length=50)
    horizon: int
    features: str = Field(sa_column=Column(Text))  # JSON serialized feature list
    parameters: str = Field(sa_column=Column(Text))  # JSON serialized parameters
    training_date: datetime
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = Field(default=False)
    performance_metrics: str = Field(sa_column=Column(Text))  # JSON serialized metrics


class WalkForwardRun(SQLModel, table=True):
    """Walk-forward validation runs."""
    __tablename__ = "walk_forward_runs"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    model_id: str = Field(index=True, max_length=100)
    start_date: datetime
    end_date: datetime
    train_window_start: datetime
    train_window_end: datetime
    test_window_start: datetime
    test_window_end: datetime
    metrics: str = Field(sa_column=Column(Text))  # JSON serialized metrics
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ModelLiveScore(SQLModel, table=True):
    """Live model performance scores."""
    __tablename__ = "model_live_scores"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    model_id: str = Field(index=True, max_length=100)
    timestamp: datetime = Field(index=True)
    horizon: int
    prediction: float
    actual_return: float = Field(default=0.0)
    accuracy: float = Field(default=0.0)
    sharpe: float = Field(default=0.0)


class AccountSnapshot(SQLModel, table=True):
    """Account equity snapshots."""
    __tablename__ = "account_snapshots"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    equity: float
    available_capital: float
    total_exposure: float
    daily_pnl: float
    

class DayState(SQLModel, table=True):
    """Daily trading state for risk management."""
    __tablename__ = "day_state"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    date: datetime = Field(index=True)
    opening_equity: float
    high_water_mark: float
    can_trade: bool = Field(default=True)
    last_breach_reason: Optional[str] = Field(default=None, max_length=200)
    

class Signal(SQLModel, table=True):
    """Generated trading signals."""
    __tablename__ = "signals"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    model_id: str = Field(max_length=100)
    horizon: int
    side: int  # -1, 0, 1
    confidence: float
    predicted_return: float
    

class Order(SQLModel, table=True):
    """Order records."""
    __tablename__ = "orders"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: str = Field(index=True, max_length=100)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(max_length=20)
    side: str = Field(max_length=10)  # buy, sell
    order_type: str = Field(max_length=20)  # market, limit, stop
    size: float
    price: float
    status: str = Field(max_length=20)  # pending, filled, cancelled, rejected
    

class Fill(SQLModel, table=True):
    """Order fill records."""
    __tablename__ = "fills"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: str = Field(index=True, max_length=100)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(max_length=20)
    side: str = Field(max_length=10)  # buy, sell
    size: float
    price: float
    fee: float
    

class Position(SQLModel, table=True):
    """Current position records."""
    __tablename__ = "positions"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    symbol: str = Field(index=True, max_length=20)
    side: str = Field(max_length=10)  # long, short, neutral
    size: float
    entry_price: float
    timestamp: datetime = Field(index=True)
    unrealized_pnl: float
