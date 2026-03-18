"""SQLAlchemy models for BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, List

from sqlalchemy import (
    Column, Integer, String, DateTime, Numeric, Boolean, Text,
    ForeignKey, Index, Float, JSON, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.sql import func

Base = declarative_base()


class Instrument(Base):
    """Trading instrument information."""
    __tablename__ = "instruments"
    
    id = Column(Integer, primary_key=True)
    symbol = Column(String(20), unique=True, nullable=False, index=True)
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


class PriceBars1h(Base):
    """Hourly price bars."""
    __tablename__ = "price_bars_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    open = Column(Numeric(20, 10), nullable=False)
    high = Column(Numeric(20, 10), nullable=False)
    low = Column(Numeric(20, 10), nullable=False)
    close = Column(Numeric(20, 10), nullable=False)
    volume = Column(Numeric(30, 10), nullable=False)
    quote_volume = Column(Numeric(30, 10))
    trades = Column(Integer)
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_price_bars_1h_inst_ts", "instrument_id", "timestamp"),
    )


class CgFunding1h(Base):
    """CoinGlass funding rate data (hourly)."""
    __tablename__ = "cg_funding_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    funding_rate = Column(Numeric(20, 10), nullable=False)
    funding_rate_high = Column(Numeric(20, 10))
    funding_rate_low = Column(Numeric(20, 10))
    funding_rate_open = Column(Numeric(20, 10))
    funding_rate_close = Column(Numeric(20, 10))
    volume = Column(Numeric(30, 10))
    notional = Column(Numeric(30, 10))
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_cg_funding_1h_inst_ts", "instrument_id", "timestamp"),
    )


class CgOi1h(Base):
    """CoinGlass open interest data (hourly)."""
    __tablename__ = "cg_oi_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    open_interest = Column(Numeric(30, 10), nullable=False)
    open_interest_high = Column(Numeric(30, 10))
    open_interest_low = Column(Numeric(30, 10))
    open_interest_close = Column(Numeric(30, 10))
    volume = Column(Numeric(30, 10))
    notional = Column(Numeric(30, 10))
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_cg_oi_1h_inst_ts", "instrument_id", "timestamp"),
    )


class CgLiquidations1h(Base):
    """CoinGlass liquidation data (hourly)."""
    __tablename__ = "cg_liquidations_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    long_liquidation_amount = Column(Numeric(30, 10), default=0)
    long_liquidation_usd = Column(Numeric(30, 10), default=0)
    short_liquidation_amount = Column(Numeric(30, 10), default=0)
    short_liquidation_usd = Column(Numeric(30, 10), default=0)
    total_liquidation_amount = Column(Numeric(30, 10), default=0)
    total_liquidation_usd = Column(Numeric(30, 10), default=0)
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_cg_liq_1h_inst_ts", "instrument_id", "timestamp"),
    )


class CgLongShort1h(Base):
    """CoinGlass long/short ratio data (hourly)."""
    __tablename__ = "cg_long_short_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    long_short_ratio = Column(Numeric(20, 10), nullable=False)
    long_account_pct = Column(Numeric(10, 4), nullable=False)
    short_account_pct = Column(Numeric(10, 4), nullable=False)
    long_position_pct = Column(Numeric(10, 4), nullable=False)
    short_position_pct = Column(Numeric(10, 4), nullable=False)
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_cg_ls_1h_inst_ts", "instrument_id", "timestamp"),
    )


class CgTakerFlow1h(Base):
    """CoinGlass taker buy/sell flow data (hourly)."""
    __tablename__ = "cg_taker_flow_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    taker_buy_volume = Column(Numeric(30, 10), nullable=False)
    taker_sell_volume = Column(Numeric(30, 10), nullable=False)
    taker_buy_notional = Column(Numeric(30, 10))
    taker_sell_notional = Column(Numeric(30, 10))
    taker_buy_ratio = Column(Numeric(20, 10))
    taker_sell_ratio = Column(Numeric(20, 10))
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_cg_tf_1h_inst_ts", "instrument_id", "timestamp"),
    )


class FeatureStore1h(Base):
    """Computed features (hourly)."""
    __tablename__ = "feature_store_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    features = Column(JSON, nullable=False)
    feature_hash = Column(String(64))
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_fs_1h_inst_ts", "instrument_id", "timestamp"),
    )


class Labels1h(Base):
    """Training labels (hourly)."""
    __tablename__ = "labels_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    horizon = Column(Integer, nullable=False)  # 1, 4, 8, 12, 24 hours
    forward_return = Column(Numeric(20, 10), nullable=False)
    ternary_label = Column(Integer, nullable=False)  # -1, 0, 1
    mfe = Column(Numeric(20, 10))  # Maximum favorable excursion
    mae = Column(Numeric(20, 10))  # Maximum adverse excursion
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_labels_1h_inst_ts_horizon", "instrument_id", "timestamp", "horizon"),
    )


class Regimes1h(Base):
    """Market regime labels (hourly)."""
    __tablename__ = "regimes_1h"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    regime = Column(String(50), nullable=False)  # trend_up, trend_down, etc.
    confidence = Column(Numeric(10, 4))
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_regimes_1h_inst_ts", "instrument_id", "timestamp"),
    )


class ModelRegistry(Base):
    """Model registry for trained models."""
    __tablename__ = "model_registry"
    
    id = Column(Integer, primary_key=True)
    model_name = Column(String(100), nullable=False, index=True)
    model_type = Column(String(50), nullable=False)  # sklearn, lightgbm, etc.
    horizon = Column(Integer, nullable=False, index=True)
    version = Column(String(20), nullable=False)
    model_path = Column(String(500), nullable=False)
    feature_names = Column(JSON, nullable=False)
    hyperparameters = Column(JSON, nullable=False)
    metrics = Column(JSON)
    is_active = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class WalkForwardRuns(Base):
    """Walk-forward validation runs."""
    __tablename__ = "walk_forward_runs"
    
    id = Column(Integer, primary_key=True)
    run_id = Column(String(100), unique=True, nullable=False, index=True)
    model_name = Column(String(100), nullable=False)
    horizon = Column(Integer, nullable=False)
    train_start = Column(DateTime, nullable=False)
    train_end = Column(DateTime, nullable=False)
    test_start = Column(DateTime, nullable=False)
    test_end = Column(DateTime, nullable=False)
    fold_number = Column(Integer, nullable=False)
    metrics = Column(JSON)
    status = Column(String(20), default="pending")  # pending, running, completed, failed
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class ModelLiveScores(Base):
    """Live model performance tracking."""
    __tablename__ = "model_live_scores"
    
    id = Column(Integer, primary_key=True)
    model_name = Column(String(100), nullable=False, index=True)
    horizon = Column(Integer, nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    prediction = Column(Numeric(10, 4), nullable=False)
    actual = Column(Numeric(10, 4))
    is_correct = Column(Boolean)
    confidence = Column(Numeric(10, 4))
    created_at = Column(DateTime, default=func.now())


class AccountSnapshots(Base):
    """Account equity snapshots."""
    __tablename__ = "account_snapshots"
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    equity = Column(Numeric(20, 10), nullable=False)
    cash = Column(Numeric(20, 10), nullable=False)
    margin_used = Column(Numeric(20, 10), nullable=False)
    margin_available = Column(Numeric(20, 10), nullable=False)
    unrealized_pnl = Column(Numeric(20, 10), default=0)
    realized_pnl = Column(Numeric(20, 10), default=0)
    can_trade = Column(Boolean, default=True)
    breach_reason = Column(String(200))
    created_at = Column(DateTime, default=func.now())


class DayState(Base):
    """Daily trading state for risk management."""
    __tablename__ = "day_state"
    
    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False, index=True)  # 00:00 UTC
    opening_equity = Column(Numeric(20, 10), nullable=False)
    eod_high_water_mark = Column(Numeric(20, 10), nullable=False)
    daily_loss_floor = Column(Numeric(20, 10), nullable=False)
    eod_trailing_floor = Column(Numeric(20, 10), nullable=False)
    can_trade = Column(Boolean, default=True)
    breach_reason = Column(String(200))
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class Signals(Base):
    """Trading signals."""
    __tablename__ = "signals"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    horizon = Column(Integer, nullable=False)
    side = Column(Integer, nullable=False)  # -1, 0, 1
    probability = Column(Numeric(10, 4), nullable=False)
    confidence = Column(Numeric(10, 4), nullable=False)
    model_name = Column(String(100), nullable=False)
    metadata = Column(JSON)
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_signals_inst_ts", "instrument_id", "timestamp"),
    )


class Orders(Base):
    """Order records."""
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True)
    order_id = Column(String(100), unique=True, nullable=False, index=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    side = Column(String(10), nullable=False)  # buy, sell
    order_type = Column(String(20), nullable=False)  # market, limit, stop
    quantity = Column(Numeric(20, 10), nullable=False)
    price = Column(Numeric(20, 10))
    stop_price = Column(Numeric(20, 10))
    status = Column(String(20), default="pending")  # pending, open, filled, cancelled
    filled_quantity = Column(Numeric(20, 10), default=0)
    avg_fill_price = Column(Numeric(20, 10))
    commission = Column(Numeric(20, 10), default=0)
    metadata = Column(JSON)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class Fills(Base):
    """Fill/execution records."""
    __tablename__ = "fills"
    
    id = Column(Integer, primary_key=True)
    fill_id = Column(String(100), unique=True, nullable=False, index=True)
    order_id = Column(String(100), ForeignKey("orders.order_id"), nullable=False)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    side = Column(String(10), nullable=False)
    quantity = Column(Numeric(20, 10), nullable=False)
    price = Column(Numeric(20, 10), nullable=False)
    commission = Column(Numeric(20, 10), default=0)
    fee_asset = Column(String(20), default="USD")
    created_at = Column(DateTime, default=func.now())


class Positions(Base):
    """Position records."""
    __tablename__ = "positions"
    
    id = Column(Integer, primary_key=True)
    instrument_id = Column(Integer, ForeignKey("instruments.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    side = Column(String(10), nullable=False)  # long, short, flat
    quantity = Column(Numeric(20, 10), nullable=False)
    entry_price = Column(Numeric(20, 10))
    unrealized_pnl = Column(Numeric(20, 10), default=0)
    realized_pnl = Column(Numeric(20, 10), default=0)
    margin_used = Column(Numeric(20, 10), default=0)
    leverage = Column(Numeric(10, 2), default=1)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index("idx_positions_inst_ts", "instrument_id", "timestamp"),
    )
