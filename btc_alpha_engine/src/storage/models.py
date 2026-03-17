"""SQLAlchemy models for BTC Alpha Engine."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean, Column, DateTime, Enum, Float, ForeignKey, Index, Integer, 
    Numeric, String, Text, UniqueConstraint, event
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import relationship

from src.common.types import (
    OrderSide, OrderStatus, OrderType, PositionSide, RegimeType, 
    RiskBreachType, SignalDirection, TimeInForce
)

Base = declarative_base()


# =============================================================================
# Instrument Models
# =============================================================================

class Instrument(Base):
    """Financial instrument."""
    
    __tablename__ = "instruments"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), unique=True, index=True, nullable=False)
    name = Column(String(100))
    exchange = Column(String(50))
    asset_type = Column(String(20))  # spot, future, perpetual
    base_asset = Column(String(10))
    quote_asset = Column(String(10))
    contract_size = Column(Float, default=1.0)
    price_precision = Column(Integer, default=2)
    quantity_precision = Column(Integer, default=8)
    min_quantity = Column(Float, default=0.0001)
    max_leverage = Column(Float, default=1.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("ix_instruments_symbol", "symbol"),
        Index("ix_instruments_exchange", "exchange"),
    )


# =============================================================================
# Market Data Models
# =============================================================================

class PriceBar1H(Base):
    """1-hour price bars (OHLCV)."""
    
    __tablename__ = "price_bars_1h"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    open = Column(Numeric(precision=20, scale=8), nullable=False)
    high = Column(Numeric(precision=20, scale=8), nullable=False)
    low = Column(Numeric(precision=20, scale=8), nullable=False)
    close = Column(Numeric(precision=20, scale=8), nullable=False)
    volume = Column(Numeric(precision=20, scale=8), nullable=False)
    
    __table_args__ = (
        UniqueConstraint("timestamp", "symbol"),
        Index("ix_price_bars_1h_timestamp", "timestamp"),
        Index("ix_price_bars_1h_symbol", "symbol"),
    )


class CGFunding1H(Base):
    """1-hour CoinGlass funding rate data."""
    
    __tablename__ = "cg_funding_1h"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    funding_rate = Column(Numeric(precision=10, scale=8), nullable=False)
    predicted_rate = Column(Numeric(precision=10, scale=8))
    
    __table_args__ = (
        UniqueConstraint("timestamp", "symbol"),
        Index("ix_cg_funding_1h_timestamp", "timestamp"),
        Index("ix_cg_funding_1h_symbol", "symbol"),
    )


class CGOpenInterest1H(Base):
    """1-hour CoinGlass open interest data."""
    
    __tablename__ = "cg_oi_1h"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    open_interest = Column(Numeric(precision=20, scale=8), nullable=False)
    open_interest_usd = Column(Numeric(precision=20, scale=2))
    
    __table_args__ = (
        UniqueConstraint("timestamp", "symbol"),
        Index("ix_cg_oi_1h_timestamp", "timestamp"),
        Index("ix_cg_oi_1h_symbol", "symbol"),
    )


class CGLiquidations1H(Base):
    """1-hour CoinGlass liquidation data."""
    
    __tablename__ = "cg_liquidations_1h"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    long_liquidations = Column(Numeric(precision=20, scale=8), nullable=False)
    short_liquidations = Column(Numeric(precision=20, scale=8), nullable=False)
    total_liquidations = Column(Numeric(precision=20, scale=8), nullable=False)
    
    __table_args__ = (
        UniqueConstraint("timestamp", "symbol"),
        Index("ix_cg_liquidations_1h_timestamp", "timestamp"),
        Index("ix_cg_liquidations_1h_symbol", "symbol"),
    )


class CGLongShort1H(Base):
    """1-hour CoinGlass long/short ratio data."""
    
    __tablename__ = "cg_long_short_1h"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    long_ratio = Column(Numeric(precision=10, scale=8), nullable=False)
    short_ratio = Column(Numeric(precision=10, scale=8), nullable=False)
    long_account_ratio = Column(Numeric(precision=10, scale=8))
    short_account_ratio = Column(Numeric(precision=10, scale=8))
    
    __table_args__ = (
        UniqueConstraint("timestamp", "symbol"),
        Index("ix_cg_long_short_1h_timestamp", "timestamp"),
        Index("ix_cg_long_short_1h_symbol", "symbol"),
    )


class CGTakerFlow1H(Base):
    """1-hour CoinGlass taker buy/sell flow data."""
    
    __tablename__ = "cg_taker_flow_1h"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    buy_volume = Column(Numeric(precision=20, scale=8), nullable=False)
    sell_volume = Column(Numeric(precision=20, scale=8), nullable=False)
    buy_sell_ratio = Column(Numeric(precision=10, scale=8), nullable=False)
    
    __table_args__ = (
        UniqueConstraint("timestamp", "symbol"),
        Index("ix_cg_taker_flow_1h_timestamp", "timestamp"),
        Index("ix_cg_taker_flow_1h_symbol", "symbol"),
    )


# =============================================================================
# Feature and Label Models
# =============================================================================

class FeatureStore1H(Base):
    """1-hour feature store."""
    
    __tablename__ = "feature_store_1h"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    
    # Price features
    returns_1h = Column(Float)
    returns_4h = Column(Float)
    returns_8h = Column(Float)
    returns_12h = Column(Float)
    returns_24h = Column(Float)
    realized_vol_1h = Column(Float)
    realized_vol_4h = Column(Float)
    realized_vol_8h = Column(Float)
    realized_vol_12h = Column(Float)
    realized_vol_24h = Column(Float)
    
    # Funding features
    funding_rate = Column(Float)
    funding_change_1h = Column(Float)
    funding_zscore_24h = Column(Float)
    funding_persistence_24h = Column(Float)
    funding_extreme_flag = Column(Boolean)
    
    # OI features
    oi_level = Column(Float)
    oi_change_1h = Column(Float)
    oi_acceleration_4h = Column(Float)
    oi_divergence_vs_price = Column(Float)
    
    # Liquidation features
    liquidation_imbalance = Column(Float)
    liquidation_shock = Column(Float)
    liquidation_cascade = Column(Float)
    
    # Flow features
    long_short_ratio = Column(Float)
    top_trader_ratio_change = Column(Float)
    taker_buy_sell_ratio = Column(Float)
    taker_flow_divergence = Column(Float)
    
    # Interaction features
    funding_x_oi = Column(Float)
    liquidation_x_taker_flow = Column(Float)
    
    # Regime features
    regime_flag = Column(Enum(RegimeType))
    
    __table_args__ = (
        UniqueConstraint("timestamp", "symbol"),
        Index("ix_feature_store_1h_timestamp", "timestamp"),
        Index("ix_feature_store_1h_symbol", "symbol"),
    )


class Labels1H(Base):
    """1-hour labels for model training."""
    
    __tablename__ = "labels_1h"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    
    # Horizon-specific labels
    forward_return_1h = Column(Float)
    side_label_1h = Column(Integer)  # -1, 0, 1
    mfe_1h = Column(Float)
    mae_1h = Column(Float)
    
    forward_return_4h = Column(Float)
    side_label_4h = Column(Integer)  # -1, 0, 1
    mfe_4h = Column(Float)
    mae_4h = Column(Float)
    
    forward_return_8h = Column(Float)
    side_label_8h = Column(Integer)  # -1, 0, 1
    mfe_8h = Column(Float)
    mae_8h = Column(Float)
    
    forward_return_12h = Column(Float)
    side_label_12h = Column(Integer)  # -1, 0, 1
    mfe_12h = Column(Float)
    mae_12h = Column(Float)
    
    forward_return_24h = Column(Float)
    side_label_24h = Column(Integer)  # -1, 0, 1
    mfe_24h = Column(Float)
    mae_24h = Column(Float)
    
    __table_args__ = (
        UniqueConstraint("timestamp", "symbol"),
        Index("ix_labels_1h_timestamp", "timestamp"),
        Index("ix_labels_1h_symbol", "symbol"),
    )


class Regimes1H(Base):
    """1-hour market regime classification."""
    
    __tablename__ = "regimes_1h"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    regime = Column(Enum(RegimeType), nullable=False)
    confidence = Column(Float)
    model_id = Column(String(50))
    
    __table_args__ = (
        UniqueConstraint("timestamp", "symbol"),
        Index("ix_regimes_1h_timestamp", "timestamp"),
        Index("ix_regimes_1h_symbol", "symbol"),
        Index("ix_regimes_1h_regime", "regime"),
    )


# =============================================================================
# Model Management Models
# =============================================================================

class ModelRegistry(Base):
    """Model registry for tracking trained models."""
    
    __tablename__ = "model_registry"
    
    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(String(100), unique=True, index=True, nullable=False)
    model_type = Column(String(50), nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    horizon_hours = Column(Integer, nullable=False)
    version = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    performance_metrics = Column(Text)  # JSON serialized
    hyperparameters = Column(Text)  # JSON serialized
    feature_names = Column(Text)  # JSON serialized
    training_start_date = Column(DateTime)
    training_end_date = Column(DateTime)
    
    __table_args__ = (
        Index("ix_model_registry_model_id", "model_id"),
        Index("ix_model_registry_symbol", "symbol"),
        Index("ix_model_registry_horizon", "horizon_hours"),
    )


class WalkForwardRuns(Base):
    """Walk-forward validation runs tracking."""
    
    __tablename__ = "walk_forward_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(100), unique=True, index=True, nullable=False)
    model_id = Column(String(100), ForeignKey("model_registry.model_id"), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    validation_start_date = Column(DateTime, nullable=False)
    validation_end_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    metrics = Column(Text)  # JSON serialized
    is_promoted = Column(Boolean, default=False)
    
    __table_args__ = (
        Index("ix_walk_forward_runs_run_id", "run_id"),
        Index("ix_walk_forward_runs_model_id", "model_id"),
    )


class ModelLiveScores(Base):
    """Live model performance scores."""
    
    __tablename__ = "model_live_scores"
    
    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(String(100), ForeignKey("model_registry.model_id"), nullable=False)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    horizon_hours = Column(Integer, nullable=False)
    sharpe_ratio = Column(Float)
    accuracy = Column(Float)
    calibration_score = Column(Float)
    signal_count = Column(Integer)
    
    __table_args__ = (
        UniqueConstraint("model_id", "timestamp", "symbol", "horizon_hours"),
        Index("ix_model_live_scores_model_id", "model_id"),
        Index("ix_model_live_scores_timestamp", "timestamp"),
    )


# =============================================================================
# Risk Management Models
# =============================================================================

class AccountSnapshot(Base):
    """Account snapshot for risk management."""
    
    __tablename__ = "account_snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    equity = Column(Numeric(precision=20, scale=8), nullable=False)
    cash = Column(Numeric(precision=20, scale=8), nullable=False)
    margin_used = Column(Numeric(precision=20, scale=8), nullable=False)
    margin_available = Column(Numeric(precision=20, scale=8), nullable=False)
    unrealized_pnl = Column(Numeric(precision=20, scale=8), nullable=False)
    realized_pnl = Column(Numeric(precision=20, scale=8), nullable=False)
    
    __table_args__ = (
        Index("ix_account_snapshots_timestamp", "timestamp"),
    )


class DayState(Base):
    """Daily state for risk management rules."""
    
    __tablename__ = "day_state"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, unique=True, index=True, nullable=False)
    opening_equity = Column(Numeric(precision=20, scale=8), nullable=False)
    eod_high_water_mark = Column(Numeric(precision=20, scale=8), nullable=False)
    daily_loss_floor = Column(Numeric(precision=20, scale=8), nullable=False)
    eod_trailing_floor = Column(Numeric(precision=20, scale=8), nullable=False)
    can_trade = Column(Boolean, default=True)
    breach_reason = Column(Enum(RiskBreachType))
    
    __table_args__ = (
        Index("ix_day_state_date", "date"),
    )


# =============================================================================
# Trading Models
# =============================================================================

class Signal(Base):
    """Trading signals generated by models."""
    
    __tablename__ = "signals"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    horizon_hours = Column(Integer, nullable=False)
    direction = Column(Enum(SignalDirection), nullable=False)
    confidence = Column(Float)
    probability = Column(Float)
    model_id = Column(String(100), ForeignKey("model_registry.model_id"), nullable=False)
    features_json = Column(Text)  # JSON serialized features
    metadata_json = Column(Text)  # JSON serialized metadata
    
    __table_args__ = (
        Index("ix_signals_timestamp", "timestamp"),
        Index("ix_signals_symbol", "symbol"),
        Index("ix_signals_model_id", "model_id"),
    )


class Order(Base):
    """Trading orders."""
    
    __tablename__ = "orders"
    
    id = Column(String(100), primary_key=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    side = Column(Enum(OrderSide), nullable=False)
    order_type = Column(Enum(OrderType), nullable=False)
    quantity = Column(Numeric(precision=20, scale=8), nullable=False)
    price = Column(Numeric(precision=20, scale=8))
    stop_price = Column(Numeric(precision=20, scale=8))
    time_in_force = Column(Enum(TimeInForce), default=TimeInForce.GTC)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING)
    filled_quantity = Column(Numeric(precision=20, scale=8), default=0)
    avg_fill_price = Column(Numeric(precision=20, scale=8))
    
    __table_args__ = (
        Index("ix_orders_timestamp", "timestamp"),
        Index("ix_orders_symbol", "symbol"),
        Index("ix_orders_status", "status"),
    )


class Fill(Base):
    """Order fills."""
    
    __tablename__ = "fills"
    
    id = Column(String(100), primary_key=True)
    order_id = Column(String(100), ForeignKey("orders.id"), nullable=False)
    timestamp = Column(DateTime, index=True, nullable=False)
    symbol = Column(String(20), index=True, nullable=False)
    side = Column(Enum(OrderSide), nullable=False)
    quantity = Column(Numeric(precision=20, scale=8), nullable=False)
    price = Column(Numeric(precision=20, scale=8), nullable=False)
    fee = Column(Numeric(precision=20, scale=8), nullable=False)
    
    __table_args__ = (
        Index("ix_fills_timestamp", "timestamp"),
        Index("ix_fills_symbol", "symbol"),
        Index("ix_fills_order_id", "order_id"),
    )


class Position(Base):
    """Trading positions."""
    
    __tablename__ = "positions"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), unique=True, index=True, nullable=False)
    side = Column(Enum(PositionSide), nullable=False)
    quantity = Column(Numeric(precision=20, scale=8), nullable=False)
    entry_price = Column(Numeric(precision=20, scale=8), nullable=False)
    current_price = Column(Numeric(precision=20, scale=8), nullable=False)
    unrealized_pnl = Column(Numeric(precision=20, scale=8), nullable=False)
    realized_pnl = Column(Numeric(precision=20, scale=8), nullable=False)
    margin_used = Column(Numeric(precision=20, scale=8), nullable=False)
    leverage = Column(Numeric(precision=10, scale=2), nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("ix_positions_symbol", "symbol"),
    )


# =============================================================================
# Event Listeners
# =============================================================================

@event.listens_for(Order, "before_update")
def order_before_update(mapper, connection, target):
    """Update timestamp on order status change."""
    target.timestamp = datetime.utcnow()


@event.listens_for(Position, "before_update")
def position_before_update(mapper, connection, target):
    """Update timestamp on position change."""
    target.updated_at = datetime.utcnow()