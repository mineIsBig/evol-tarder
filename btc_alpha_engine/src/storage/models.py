"""SQLModel database models for BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any
from enum import Enum

from sqlmodel import SQLModel, Field, Relationship, create_engine
from sqlalchemy import Column, String, JSON, Float, Integer, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid

from src.common.types import Side, PositionSide, OrderStatus, SignalType


class Instrument(SQLModel, table=True):
    """Trading instrument information."""
    __tablename__ = "instruments"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    symbol: str = Field(index=True, unique=True)
    base_currency: str
    exchange: str
    tick_size: Decimal
    lot_size: Decimal
    min_order_size: Decimal
    max_leverage: float
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class PriceBar1h(SQLModel, table=True):
    """Hourly price bars."""
    __tablename__ = "price_bars_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    open: float
    high: float
    low: float
    close: float
    volume: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class CgFunding1h(SQLModel, table=True):
    """Hourly CoinGlass funding rate data."""
    __tablename__ = "cg_funding_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class CgOi1h(SQLModel, table=True):
    """Hourly CoinGlass open interest data."""
    __tablename__ = "cg_oi_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    open_interest: float
    volume: float
    price: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class CgLiquidations1h(SQLModel, table=True):
    """Hourly CoinGlass liquidation data."""
    __tablename__ = "cg_liquidations_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    side: str  # "long" or "short"
    quantity: float
    price: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class CgLongShort1h(SQLModel, table=True):
    """Hourly CoinGlass long/short ratio data."""
    __tablename__ = "cg_long_short_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class CgTakerFlow1h(SQLModel, table=True):
    """Hourly CoinGlass taker buy/sell flow data."""
    __tablename__ = "cg_taker_flow_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class FeatureStore1h(SQLModel, table=True):
    """Hourly feature store."""
    __tablename__ = "feature_store_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    features: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class Label1h(SQLModel, table=True):
    """Hourly labels for training."""
    __tablename__ = "labels_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    horizon: int  # 1, 4, 8, 12, 24 hours
    forward_return: float
    ternary_label: int  # -1, 0, 1
    mfe: Optional[float] = None  # Maximum favorable excursion
    mae: Optional[float] = None  # Maximum adverse excursion
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class Regime1h(SQLModel, table=True):
    """Hourly market regime data."""
    __tablename__ = "regimes_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    trend_up: bool = False
    trend_down: bool = False
    mean_revert: bool = False
    crowded_long: bool = False
    crowded_short: bool = False
    panic_flush: bool = False
    squeeze: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class ModelRegistry(SQLModel, table=True):
    """Model registry for trained models."""
    __tablename__ = "model_registry"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    model_name: str = Field(index=True)
    model_type: str  # sklearn, lightgbm, etc.
    model_version: str = Field(index=True)
    horizon: int  # 1, 4, 8, 12, 24 hours
    model_path: str  # Path to saved model file
    feature_importance: Dict[str, float] = Field(default={}, sa_column=Column(JSON))
    hyperparameters: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    performance_metrics: Dict[str, float] = Field(default={}, sa_column=Column(JSON))
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class WalkForwardRun(SQLModel, table=True):
    """Walk-forward validation run records."""
    __tablename__ = "walk_forward_runs"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    run_id: str = Field(index=True)
    model_name: str
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    purge_start: datetime
    purge_end: datetime
    performance_metrics: Dict[str, float] = Field(default={}, sa_column=Column(JSON))
    model_version: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class ModelLiveScore(SQLModel, table=True):
    """Live performance scores for models."""
    __tablename__ = "model_live_scores"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    model_name: str = Field(index=True)
    model_version: str = Field(index=True)
    timestamp: datetime = Field(index=True)
    horizon: int
    prediction_accuracy: float
    sharpe_ratio: float
    max_drawdown: float
    num_predictions: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class AccountSnapshot(SQLModel, table=True):
    """Account equity snapshots."""
    __tablename__ = "account_snapshots"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float
    realized_pnl: float
    can_trade: bool
    breach_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class DayState(SQLModel, table=True):
    """Daily trading state for risk management."""
    __tablename__ = "day_state"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    date: datetime = Field(index=True)
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool
    breach_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class Signal(SQLModel, table=True):
    """Trading signals."""
    __tablename__ = "signals"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    horizon: int
    side: int  # -1, 0, 1
    probability: float
    confidence: float
    model_name: str
    metadata: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class Order(SQLModel, table=True):
    """Order records."""
    __tablename__ = "orders"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: str = Field(index=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    side: int  # -1, 0, 1
    order_type: str  # market, limit, etc.
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: str  # pending, open, filled, etc.
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    commission: float = 0.0
    metadata: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class Fill(SQLModel, table=True):
    """Fill/execution records."""
    __tablename__ = "fills"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    fill_id: str = Field(index=True)
    order_id: str = Field(index=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    side: int  # -1, 0, 1
    quantity: float
    price: float
    commission: float = 0.0
    fee_asset: str = "USD"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )


class Position(SQLModel, table=True):
    """Position records."""
    __tablename__ = "positions"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True)
    side: str  # long, short, flat
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    __table_args__ = (
        {"extend_existing": True}
    )
