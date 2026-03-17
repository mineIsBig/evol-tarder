# src/storage/models.py
"""SQLAlchemy models for BTC Alpha Engine database."""
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text,
    ForeignKey, Index, UniqueConstraint, BigInteger
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.dialects.postgresql import JSONB

Base = declarative_base()


class Instrument(Base):
    """Trading instrument."""
    __tablename__ = 'instruments'
    
    id = Column(Integer, primary_key=True)
    symbol = Column(String(20), unique=True, nullable=False)
    name = Column(String(100))
    base_currency = Column(String(10))
    quote_currency = Column(String(10))
    exchange = Column(String(50))
    tick_size = Column(Float)
    lot_size = Column(Float)
    min_order_size = Column(Float)
    max_leverage = Column(Float)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (Index('idx_instruments_symbol', 'symbol'),)


class PriceBars1h(Base):
    """1-hour price bars."""
    __tablename__ = 'price_bars_1h'
    
    timestamp = Column(DateTime, primary_key=True)
    symbol = Column(String(20), primary_key=True)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Float, nullable=False)
    quote_volume = Column(Float)
    trades = Column(Integer)
    
    __table_args__ = (
        Index('idx_price_bars_1h_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_price_bars_1h_timestamp', 'timestamp'),
    )


class CgFunding1h(Base):
    """1-hour CoinGlass funding rate data."""
    __tablename__ = 'cg_funding_1h'
    
    timestamp = Column(DateTime, primary_key=True)
    symbol = Column(String(20), primary_key=True)
    funding_rate = Column(Float, nullable=False)
    funding_rate_high = Column(Float)
    funding_rate_low = Column(Float)
    funding_rate_open = Column(Float)
    funding_rate_close = Column(Float)
    volume = Column(Float)
    notional = Column(Float)
    
    __table_args__ = (
        Index('idx_cg_funding_1h_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_cg_funding_1h_timestamp', 'timestamp'),
    )


class CgOi1h(Base):
    """1-hour CoinGlass open interest data."""
    __tablename__ = 'cg_oi_1h'
    
    timestamp = Column(DateTime, primary_key=True)
    symbol = Column(String(20), primary_key=True)
    open_interest = Column(Float, nullable=False)
    open_interest_high = Column(Float)
    open_interest_low = Column(Float)
    open_interest_close = Column(Float)
    volume = Column(Float)
    notional = Column(Float)
    
    __table_args__ = (
        Index('idx_cg_oi_1h_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_cg_oi_1h_timestamp', 'timestamp'),
    )


class CgLiquidations1h(Base):
    """1-hour CoinGlass liquidation data."""
    __tablename__ = 'cg_liquidations_1h'
    
    timestamp = Column(DateTime, primary_key=True)
    symbol = Column(String(20), primary_key=True)
    long_liquidation_amount = Column(Float)
    long_liquidation_usd = Column(Float)
    short_liquidation_amount = Column(Float)
    short_liquidation_usd = Column(Float)
    total_liquidation_amount = Column(Float)
    total_liquidation_usd = Column(Float)
    
    __table_args__ = (
        Index('idx_cg_liquidations_1h_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_cg_liquidations_1h_timestamp', 'timestamp'),
    )


class CgLongShort1h(Base):
    """1-hour CoinGlass long/short ratio data."""
    __tablename__ = 'cg_long_short_1h'
    
    timestamp = Column(DateTime, primary_key=True)
    symbol = Column(String(20), primary_key=True)
    long_short_ratio = Column(Float)
    long_account_pct = Column(Float)
    short_account_pct = Column(Float)
    long_position_pct = Column(Float)
    short_position_pct = Column(Float)
    
    __table_args__ = (
        Index('idx_cg_long_short_1h_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_cg_long_short_1h_timestamp', 'timestamp'),
    )


class CgTakerFlow1h(Base):
    """1-hour CoinGlass taker flow data."""
    __tablename__ = 'cg_taker_flow_1h'
    
    timestamp = Column(DateTime, primary_key=True)
    symbol = Column(String(20), primary_key=True)
    taker_buy_volume = Column(Float)
    taker_sell_volume = Column(Float)
    taker_buy_notional = Column(Float)
    taker_sell_notional = Column(Float)
    taker_buy_ratio = Column(Float)
    taker_sell_ratio = Column(Float)
    
    __table_args__ = (
        Index('idx_cg_taker_flow_1h_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_cg_taker_flow_1h_timestamp', 'timestamp'),
    )


class FeatureStore1h(Base):
    """1-hour feature store."""
    __tablename__ = 'feature_store_1h'
    
    timestamp = Column(DateTime, primary_key=True)
    symbol = Column(String(20), primary_key=True)
    features = Column(JSONB)  # Store features as JSON
    feature_names = Column(Text)  # Comma-separated list of feature names
    
    __table_args__ = (
        Index('idx_feature_store_1h_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_feature_store_1h_timestamp', 'timestamp'),
    )


class Labels1h(Base):
    """1-hour labels for supervised learning."""
    __tablename__ = 'labels_1h'
    
    timestamp = Column(DateTime, primary_key=True)
    symbol = Column(String(20), primary_key=True)
    horizon = Column(String(10), primary_key=True)
    return_1h = Column(Float)
    return_4h = Column(Float)
    return_8h = Column(Float)
    return_12h = Column(Float)
    return_24h = Column(Float)
    side_label = Column(Integer)  # -1, 0, 1
    mfe = Column(Float)  # Maximum favorable excursion
    mae = Column(Float)  # Maximum adverse excursion
    meta_label = Column(Integer)  # Optional meta-label
    
    __table_args__ = (
        Index('idx_labels_1h_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_labels_1h_timestamp', 'timestamp'),
        Index('idx_labels_1h_horizon', 'horizon'),
    )


class Regimes1h(Base):
    """1-hour regime classification."""
    __tablename__ = 'regimes_1h'
    
    timestamp = Column(DateTime, primary_key=True)
    symbol = Column(String(20), primary_key=True)
    regime = Column(String(50))  # trend_up, trend_down, mean_revert, etc.
    confidence = Column(Float)
    features = Column(JSONB)  # Regime features
    
    __table_args__ = (
        Index('idx_regimes_1h_symbol_timestamp', 'symbol', 'timestamp'),
        Index('idx_regimes_1h_timestamp', 'timestamp'),
        Index('idx_regimes_1h_regime', 'regime'),
    )


class ModelRegistry(Base):
    """Model registry for tracking trained models."""
    __tablename__ = 'model_registry'
    
    id = Column(String(100), primary_key=True)
    name = Column(String(100), nullable=False)
    version = Column(String(20))
    model_type = Column(String(50))  # logistic_regression, lightgbm, etc.
    horizon = Column(String(10))  # 1h, 4h, 8h, 12h, 24h
    features = Column(Text)  # Comma-separated list of features
    parameters = Column(JSONB)
    metrics = Column(JSONB)  # Training metrics
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    __table_args__ = (
        Index('idx_model_registry_name_version', 'name', 'version'),
        Index('idx_model_registry_horizon', 'horizon'),
        Index('idx_model_registry_created_at', 'created_at'),
    )


class WalkForwardRuns(Base):
    """Walk-forward validation runs."""
    __tablename__ = 'walk_forward_runs'
    
    id = Column(Integer, primary_key=True)
    model_id = Column(String(100), ForeignKey('model_registry.id'))
    fold_id = Column(Integer)
    train_start = Column(DateTime)
    train_end = Column(DateTime)
    test_start = Column(DateTime)
    test_end = Column(DateTime)
    metrics = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_walk_forward_runs_model_id', 'model_id'),
        Index('idx_walk_forward_runs_fold_id', 'fold_id'),
        Index('idx_walk_forward_runs_created_at', 'created_at'),
        UniqueConstraint('model_id', 'fold_id', name='uq_model_fold'),
    )


class ModelLiveScores(Base):
    """Live model scores and performance tracking."""
    __tablename__ = 'model_live_scores'
    
    timestamp = Column(DateTime, primary_key=True)
    model_id = Column(String(100), primary_key=True)
    symbol = Column(String(20), primary_key=True)
    score = Column(Float)
    confidence = Column(Float)
    features = Column(JSONB)
    
    __table_args__ = (
        Index('idx_model_live_scores_model_id', 'model_id'),
        Index('idx_model_live_scores_timestamp', 'timestamp'),
    )


class AccountSnapshots(Base):
    """Account state snapshots."""
    __tablename__ = 'account_snapshots'
    
    timestamp = Column(DateTime, primary_key=True)
    equity = Column(Float, nullable=False)
    cash = Column(Float, nullable=False)
    buying_power = Column(Float)
    margin_used = Column(Float)
    unrealized_pnl = Column(Float)
    realized_pnl = Column(Float)
    positions_value = Column(Float)
    
    __table_args__ = (Index('idx_account_snapshots_timestamp', 'timestamp'),)


class DayState(Base):
    """Daily trading state for risk management."""
    __tablename__ = 'day_state'
    
    date = Column(DateTime, primary_key=True)
    opening_equity = Column(Float, nullable=False)
    eod_high_water_mark = Column(Float, nullable=False)
    daily_loss_floor = Column(Float, nullable=False)
    eod_trailing_floor = Column(Float, nullable=False)
    breach_occurred = Column(Boolean, default=False)
    breach_reason = Column(Text)
    can_trade = Column(Boolean, default=True)
    
    __table_args__ = (Index('idx_day_state_date', 'date'),)


class Signals(Base):
    """Trading signals generated by models."""
    __tablename__ = 'signals'
    
    id = Column(String(100), primary_key=True)
    timestamp = Column(DateTime, nullable=False)
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # long, short, neutral
    confidence = Column(Float, nullable=False)
    horizon = Column(String(10), nullable=False)
    model_id = Column(String(100), ForeignKey('model_registry.id'))
    features = Column(JSONB)
    metadata_ = Column('metadata', JSONB)  # Renamed to avoid Python keyword
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_signals_timestamp', 'timestamp'),
        Index('idx_signals_symbol', 'symbol'),
        Index('idx_signals_model_id', 'model_id'),
        Index('idx_signals_horizon', 'horizon'),
    )


class Orders(Base):
    """Trading orders."""
    __tablename__ = 'orders'
    
    id = Column(String(100), primary_key=True)
    timestamp = Column(DateTime, nullable=False)
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # buy, sell
    order_type = Column(String(20), nullable=False)  # market, limit, stop
    quantity = Column(Float, nullable=False)
    price = Column(Float)
    stop_price = Column(Float)
    status = Column(String(20), nullable=False)  # pending, open, filled, cancelled
    filled_quantity = Column(Float, default=0.0)
    avg_fill_price = Column(Float)
    commission = Column(Float, default=0.0)
    metadata_ = Column('metadata', JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_orders_timestamp', 'timestamp'),
        Index('idx_orders_symbol', 'symbol'),
        Index('idx_orders_status', 'status'),
        Index('idx_orders_created_at', 'created_at'),
    )


class Fills(Base):
    """Order fills/executions."""
    __tablename__ = 'fills'
    
    id = Column(String(100), primary_key=True)
    order_id = Column(String(100), ForeignKey('orders.id'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # buy, sell
    quantity = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    commission = Column(Float, default=0.0)
    fee_asset = Column(String(20))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_fills_timestamp', 'timestamp'),
        Index('idx_fills_symbol', 'symbol'),
        Index('idx_fills_order_id', 'order_id'),
        Index('idx_fills_created_at', 'created_at'),
    )


class Positions(Base):
    """Current positions."""
    __tablename__ = 'positions'
    
    symbol = Column(String(20), primary_key=True)
    side = Column(String(10), nullable=False)  # long, short, flat
    quantity = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    unrealized_pnl = Column(Float, default=0.0)
    realized_pnl = Column(Float, default=0.0)
    margin_used = Column(Float, default=0.0)
    leverage = Column(Float, default=1.0)
    timestamp = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_positions_symbol', 'symbol'),
        Index('idx_positions_timestamp', 'timestamp'),
    )