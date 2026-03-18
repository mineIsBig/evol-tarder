"""SQLAlchemy models for BTC Alpha Engine."""
from datetime import datetime
from typing import Optional, Dict, Any
from decimal import Decimal

from sqlalchemy import (
    Column, Integer, String, DateTime, Numeric, Boolean, Text, 
    ForeignKey, Index, Float, JSON, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.sql import func

Base = declarative_base()


class Instrument(Base):
    """Instrument/trading pair information."""
    __tablename__ = "instruments"
    
    id = Column(Integer, primary_key=True)
    symbol = Column(String(20), unique=True, nullable=False)
    base_currency = Column(String(10), nullable=False)
    quote_currency = Column(String(10), nullable=False)
    exchange = Column(String(50), nullable=False)
    tick_size = Column(Numeric(20, 10), nullable=False)
    lot_size = Column(Numeric(20, 10), nullable=False)
    min_order_size = Column(Numeric(20, 10), nullable=False)
    max_leverage = Column(Numeric(10, 2), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    price_bars = relationship("PriceBar1h", back_populates="instrument", cascade="all, delete-orphan")
    funding_data = relationship("CgFunding1h", back_populates="instrument", cascade="all, delete-orphan")
    oi_data = relationship("CgOi1h", back_populates="instrument", cascade="all, delete-orphan")
    liquidation_data = relationship("CgLiquidations1h", back_populates="instrument", cascade="all, delete-orphan")
    long_short_data = relationship("CgLongShort1h", back_populates="instrument", cascade="all, delete-orphan")
    taker_flow_data = relationship("CgTakerFlow1h", back_populates="instrument", cascade="all, delete-orphan")


class PriceBar1h(Base):
    """Hourly price bars."""
    __tablename__ = "price_bars_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    open_price = Column(Numeric(20, 10), nullable=False)
    high_price = Column(Numeric(20, 10), nullable=False)
    low_price = Column(Numeric(20, 10), nullable=False)
    close_price = Column(Numeric(20, 10), nullable=False)
    volume = Column(Numeric(30, 10), nullable=False)
    quote_volume = Column(Numeric(30, 10))
    trades = Column(Integer)
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    instrument = relationship("Instrument", back_populates="price_bars")
    
    # Indexes
    __table_args__ = (
        Index("idx_price_bars_1h_timestamp", "timestamp"),
        Index("idx_price_bars_1h_instrument_timestamp", "instrument_id", "timestamp", unique=True),
    )


class CgFunding1h(Base):
    """Hourly CoinGlass funding rate data."""
    __tablename__ = "cg_funding_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    funding_rate = Column(Numeric(20, 10), nullable=False)
    mark_price = Column(Numeric(20, 10))
    index_price = Column(Numeric(20, 10))
    open_interest = Column(Numeric(30, 10))
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    instrument = relationship("Instrument", back_populates="funding_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_cg_funding_1h_timestamp", "timestamp"),
        Index("idx_cg_funding_1h_instrument_timestamp", "instrument_id", "timestamp", unique=True),
    )


class CgOi1h(Base):
    """Hourly CoinGlass open interest data."""
    __tablename__ = "cg_oi_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    open_interest = Column(Numeric(30, 10), nullable=False)
    volume = Column(Numeric(30, 10))
    price = Column(Numeric(20, 10))
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    instrument = relationship("Instrument", back_populates="oi_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_cg_oi_1h_timestamp", "timestamp"),
        Index("idx_cg_oi_1h_instrument_timestamp", "instrument_id", "timestamp", unique=True),
    )


class CgLiquidations1h(Base):
    """Hourly CoinGlass liquidation data."""
    __tablename__ = "cg_liquidations_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    long_liquidation_quantity = Column(Numeric(30, 10), default=0)
    short_liquidation_quantity = Column(Numeric(30, 10), default=0)
    total_liquidation_quantity = Column(Numeric(30, 10), nullable=False)
    long_liquidation_price = Column(Numeric(20, 10))
    short_liquidation_price = Column(Numeric(20, 10))
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    instrument = relationship("Instrument", back_populates="liquidation_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_cg_liquidations_1h_timestamp", "timestamp"),
        Index("idx_cg_liquidations_1h_instrument_timestamp", "instrument_id", "timestamp", unique=True),
    )


class CgLongShort1h(Base):
    """Hourly CoinGlass long/short ratio data."""
    __tablename__ = "cg_long_short_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    long_short_ratio = Column(Numeric(20, 10), nullable=False)
    long_account_pct = Column(Numeric(10, 4), nullable=False)
    short_account_pct = Column(Numeric(10, 4), nullable=False)
    long_position_pct = Column(Numeric(10, 4), nullable=False)
    short_position_pct = Column(Numeric(10, 4), nullable=False)
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    instrument = relationship("Instrument", back_populates="long_short_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_cg_long_short_1h_timestamp", "timestamp"),
        Index("idx_cg_long_short_1h_instrument_timestamp", "instrument_id", "timestamp", unique=True),
    )


class CgTakerFlow1h(Base):
    """Hourly CoinGlass taker buy/sell flow data."""
    __tablename__ = "cg_taker_flow_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    buy_volume = Column(Numeric(30, 10), nullable=False)
    sell_volume = Column(Numeric(30, 10), nullable=False)
    buy_sell_ratio = Column(Numeric(20, 10), nullable=False)
    buy_notional = Column(Numeric(30, 10))
    sell_notional = Column(Numeric(30, 10))
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    instrument = relationship("Instrument", back_populates="taker_flow_data")
    
    # Indexes
    __table_args__ = (
        Index("idx_cg_taker_flow_1h_timestamp", "timestamp"),
        Index("idx_cg_taker_flow_1h_instrument_timestamp", "instrument_id", "timestamp", unique=True),
    )


class FeatureStore1h(Base):
    """Hourly feature store."""
    __tablename__ = "feature_store_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    features = Column(JSON, nullable=False)
    feature_names = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_feature_store_1h_timestamp", "timestamp"),
        Index("idx_feature_store_1h_instrument_timestamp", "instrument_id", "timestamp", unique=True),
    )


class Labels1h(Base):
    """Hourly labels for training."""
    __tablename__ = "labels_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    horizon = Column(Integer, nullable=False)  # 1, 4, 8, 12, 24 hours
    forward_return = Column(Numeric(20, 10), nullable=False)
    ternary_label = Column(Integer, nullable=False)  # -1, 0, 1
    mfe = Column(Numeric(20, 10))  # Maximum favorable excursion
    mae = Column(Numeric(20, 10))  # Maximum adverse excursion
    created_at = Column(DateTime, default=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_labels_1h_timestamp", "timestamp"),
        Index("idx_labels_1h_instrument_timestamp_horizon", "instrument_id", "timestamp", "horizon", unique=True),
    )


class Regimes1h(Base):
    """Hourly market regime labels."""
    __tablename__ = "regimes_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    regime = Column(String(50), nullable=False)  # trend_up, trend_down, mean_revert, etc.
    confidence = Column(Numeric(10, 4))
    created_at = Column(DateTime, default=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_regimes_1h_timestamp", "timestamp"),
        Index("idx_regimes_1h_instrument_timestamp", "instrument_id", "timestamp", unique=True),
    )


class ModelRegistry(Base):
    """Model registry for trained models."""
    __tablename__ = "model_registry"
    
    id = Column(Integer, primary_key=True)
    model_name = Column(String(100), nullable=False)
    model_type = Column(String(50), nullable=False)  # sklearn, lightgbm, etc.
    horizon = Column(Integer, nullable=False)  # 1, 4, 8, 12, 24 hours
    version = Column(String(20), nullable=False)
    model_path = Column(String(500), nullable=False)
    feature_names = Column(JSON, nullable=False)
    hyperparameters = Column(JSON, nullable=False)
    metrics = Column(JSON)  # Performance metrics
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_model_registry_name_horizon", "model_name", "horizon"),
        Index("idx_model_registry_active", "is_active"),
    )


class WalkForwardRuns(Base):
    """Walk-forward validation run records."""
    __tablename__ = "walk_forward_runs"
    
    id = Column(Integer, primary_key=True)
    run_id = Column(String(100), unique=True, nullable=False)
    model_name = Column(String(100), nullable=False)
    horizon = Column(Integer, nullable=False)
    train_start = Column(DateTime, nullable=False)
    train_end = Column(DateTime, nullable=False)
    test_start = Column(DateTime, nullable=False)
    test_end = Column(DateTime, nullable=False)
    fold_number = Column(Integer, nullable=False)
    metrics = Column(JSON)  # Performance metrics for this fold
    status = Column(String(20), default="pending")  # pending, running, completed, failed
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_walk_forward_runs_run_id", "run_id"),
        Index("idx_walk_forward_runs_model_horizon", "model_name", "horizon"),
    )


class ModelLiveScores(Base):
    """Live model performance tracking."""
    __tablename__ = "model_live_scores"
    
    id = Column(Integer, primary_key=True)
    model_name = Column(String(100), nullable=False)
    horizon = Column(Integer, nullable=False)
    timestamp = Column(DateTime, nullable=False)
    prediction = Column(Numeric(10, 4), nullable=False)  # -1 to 1
    actual = Column(Numeric(10, 4))  # -1 to 1
    is_correct = Column(Boolean)
    confidence = Column(Numeric(10, 4))
    created_at = Column(DateTime, default=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_model_live_scores_timestamp", "timestamp"),
        Index("idx_model_live_scores_model_horizon", "model_name", "horizon"),
    )


class AccountSnapshots(Base):
    """Account equity snapshots."""
    __tablename__ = "account_snapshots"
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, nullable=False)
    equity = Column(Numeric(20, 10), nullable=False)
    cash = Column(Numeric(20, 10), nullable=False)
    margin_used = Column(Numeric(20, 10), nullable=False)
    margin_available = Column(Numeric(20, 10), nullable=False)
    unrealized_pnl = Column(Numeric(20, 10), default=0)
    realized_pnl = Column(Numeric(20, 10), default=0)
    can_trade = Column(Boolean, default=True)
    breach_reason = Column(String(200))
    created_at = Column(DateTime, default=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_account_snapshots_timestamp", "timestamp"),
    )


class DayState(Base):
    """Daily trading state for risk management."""
    __tablename__ = "day_state"
    
    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False)  # Date at 00:00 UTC
    opening_equity = Column(Numeric(20, 10), nullable=False)
    eod_high_water_mark = Column(Numeric(20, 10), nullable=False)
    daily_loss_floor = Column(Numeric(20, 10), nullable=False)
    eod_trailing_floor = Column(Numeric(20, 10), nullable=False)
    can_trade = Column(Boolean, default=True)
    breach_reason = Column(String(200))
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Indexes
    __table_args__ = (
        Index("idx_day_state_date", "date", unique=True),
    )


class Signal(Base):
    """Trading signals."""
    __tablename__ = "signals"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    horizon = Column(Integer, nullable=False)  # 1, 4, 8, 12, 24 hours
    side = Column(Integer, nullable=False)  # -1, 0, 1
    probability = Column(Numeric(10, 4), nullable=False)
    confidence = Column(Numeric(10, 4), nullable=False)
    model_name = Column(String(100), nullable=False)
    metadata = Column(JSON)
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    instrument = relationship("Instrument")
    
    # Indexes
    __table_args__ = (
        Index("idx_signals_timestamp", "timestamp"),
        Index("idx_signals_instrument_timestamp", "instrument_id", "timestamp"),
    )


class Order(Base):
    """Order records."""
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True)
    order_id = Column(String(100), unique=True, nullable=False)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    side = Column(String(10), nullable=False)  # buy, sell
    order_type = Column(String(20), nullable=False)  # market, limit, etc.
    quantity = Column(Numeric(20, 10), nullable=False)
    price = Column(Numeric(20, 10))
    stop_price = Column(Numeric(20, 10))
    status = Column(String(20), default="pending")  # pending, open, filled, etc.
    filled_quantity = Column(Numeric(20, 10), default=0)
    avg_fill_price = Column(Numeric(20, 10))
    commission = Column(Numeric(20, 10), default=0)
    metadata = Column(JSON)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    instrument = relationship("Instrument")
    fills = relationship("Fill", back_populates="order", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_orders_order_id", "order_id"),
        Index("idx_orders_timestamp", "timestamp"),
        Index("idx_orders_status", "status"),
    )


class Fill(Base):
    """Fill/execution records."""
    __tablename__ = "fills"
    
    id = Column(Integer, primary_key=True)
    fill_id = Column(String(100), unique=True, nullable=False)
    order_id = Column(String(100), ForeignKey("orders.order_id"), nullable=False)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    side = Column(String(10), nullable=False)  # buy, sell
    quantity = Column(Numeric(20, 10), nullable=False)
    price = Column(Numeric(20, 10), nullable=False)
    commission = Column(Numeric(20, 10), default=0)
    fee_asset = Column(String(20), default="USD")
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    order = relationship("Order", back_populates="fills")
    instrument = relationship("Instrument")
    
    # Indexes
    __table_args__ = (
        Index("idx_fills_fill_id", "fill_id"),
        Index("idx_fills_timestamp", "timestamp"),
        Index("idx_fills_order_id", "order_id"),
    )


class Position(Base):
    """Position records."""
    __tablename__ = "positions"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    side = Column(String(10), nullable=False)  # long, short, flat
    quantity = Column(Numeric(20, 10), nullable=False)
    entry_price = Column(Numeric(20, 10))
    unrealized_pnl = Column(Numeric(20, 10), default=0)
    realized_pnl = Column(Numeric(20, 10), default=0)
    margin_used = Column(Numeric(20, 10), default=0)
    leverage = Column(Numeric(10, 2), default=1)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    instrument = relationship("Instrument")
    
    # Indexes
    __table_args__ = (
        Index("idx_positions_instrument_timestamp", "instrument_id", "timestamp"),
        Index("idx_positions_side", "side"),
    )