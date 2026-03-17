"""Database models for BTC Alpha Engine."""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Float, Integer, DateTime, Boolean, Text, ForeignKey, Index
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.dialects.postgresql import JSONB

Base = declarative_base()


class Instrument(Base):
    """Trading instrument."""
    __tablename__ = 'instruments'
    
    symbol = Column(String(20), primary_key=True)
    base_currency = Column(String(10), nullable=False)
    quote_currency = Column(String(10))
    exchange = Column(String(50))
    contract_type = Column(String(20))
    tick_size = Column(Float)
    lot_size = Column(Float)
    min_order_size = Column(Float)
    max_leverage = Column(Float)
    margin_asset = Column(String(10))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    price_bars = relationship("PriceBar1H", back_populates="instrument")
    funding_data = relationship("CGFunding1H", back_populates="instrument")
    oi_data = relationship("CGOI1H", back_populates="instrument")
    liquidation_data = relationship("CGLiquidations1H", back_populates="instrument")
    long_short_data = relationship("CGLongShort1H", back_populates="instrument")
    taker_flow_data = relationship("CGTakerFlow1H", back_populates="instrument")
    feature_store = relationship("FeatureStore1H", back_populates="instrument")
    labels = relationship("Labels1H", back_populates="instrument")
    regimes = relationship("Regimes1H", back_populates="instrument")


class PriceBar1H(Base):
    """1-hour price bars."""
    __tablename__ = 'price_bars_1h'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('instruments.symbol'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Float, nullable=False)
    
    # Relationships
    instrument = relationship("Instrument", back_populates="price_bars")
    
    # Indexes
    __table_args__ = (
        Index('idx_price_bars_symbol_timestamp', 'symbol', 'timestamp'),
    )


class CGFunding1H(Base):
    """1-hour CoinGlass funding data."""
    __tablename__ = 'cg_funding_1h'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('instruments.symbol'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    funding_rate = Column(Float, nullable=False)
    predicted_rate = Column(Float)
    payment_interval = Column(Integer)
    
    # Relationships
    instrument = relationship("Instrument", back_populates="funding_data")
    
    # Indexes
    __table_args__ = (
        Index('idx_cg_funding_symbol_timestamp', 'symbol', 'timestamp'),
    )


class CGOI1H(Base):
    """1-hour CoinGlass open interest data."""
    __tablename__ = 'cg_oi_1h'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('instruments.symbol'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    open_interest = Column(Float, nullable=False)
    oi_change_1h = Column(Float)
    oi_change_4h = Column(Float)
    oi_change_24h = Column(Float)
    
    # Relationships
    instrument = relationship("Instrument", back_populates="oi_data")
    
    # Indexes
    __table_args__ = (
        Index('idx_cg_oi_symbol_timestamp', 'symbol', 'timestamp'),
    )


class CGLiquidations1H(Base):
    """1-hour CoinGlass liquidation data."""
    __tablename__ = 'cg_liquidations_1h'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('instruments.symbol'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    long_liquidations = Column(Float, nullable=False)
    short_liquidations = Column(Float, nullable=False)
    total_liquidations = Column(Float, nullable=False)
    
    # Relationships
    instrument = relationship("Instrument", back_populates="liquidation_data")
    
    # Indexes
    __table_args__ = (
        Index('idx_cg_liquidations_symbol_timestamp', 'symbol', 'timestamp'),
    )


class CGLongShort1H(Base):
    """1-hour CoinGlass long/short ratio data."""
    __tablename__ = 'cg_long_short_1h'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('instruments.symbol'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    long_ratio = Column(Float, nullable=False)
    short_ratio = Column(Float, nullable=False)
    long_short_ratio = Column(Float, nullable=False)
    top_trader_long_ratio = Column(Float)
    top_trader_short_ratio = Column(Float)
    
    # Relationships
    instrument = relationship("Instrument", back_populates="long_short_data")
    
    # Indexes
    __table_args__ = (
        Index('idx_cg_long_short_symbol_timestamp', 'symbol', 'timestamp'),
    )


class CGTakerFlow1H(Base):
    """1-hour CoinGlass taker flow data."""
    __tablename__ = 'cg_taker_flow_1h'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('instruments.symbol'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    buy_volume = Column(Float, nullable=False)
    sell_volume = Column(Float, nullable=False)
    taker_buy_ratio = Column(Float, nullable=False)
    taker_sell_ratio = Column(Float, nullable=False)
    
    # Relationships
    instrument = relationship("Instrument", back_populates="taker_flow_data")
    
    # Indexes
    __table_args__ = (
        Index('idx_cg_taker_flow_symbol_timestamp', 'symbol', 'timestamp'),
    )


class FeatureStore1H(Base):
    """1-hour feature store."""
    __tablename__ = 'feature_store_1h'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('instruments.symbol'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    features = Column(JSONB, nullable=False)  # Store as JSON
    version = Column(String(20), default='1.0')
    
    # Relationships
    instrument = relationship("Instrument", back_populates="feature_store")
    
    # Indexes
    __table_args__ = (
        Index('idx_feature_store_symbol_timestamp', 'symbol', 'timestamp'),
    )


class Labels1H(Base):
    """1-hour labels for different horizons."""
    __tablename__ = 'labels_1h'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('instruments.symbol'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    horizon_hours = Column(Integer, nullable=False)  # 1, 4, 8, 12, 24
    side_label = Column(Integer, nullable=False)  # -1, 0, 1
    return_value = Column(Float)  # Actual return
    mfe = Column(Float)  # Maximum favorable excursion
    mae = Column(Float)  # Maximum adverse excursion
    meta_label = Column(Integer)  # Optional meta-label
    
    # Relationships
    instrument = relationship("Instrument", back_populates="labels")
    
    # Indexes
    __table_args__ = (
        Index('idx_labels_symbol_timestamp_horizon', 'symbol', 'timestamp', 'horizon_hours'),
    )


class Regimes1H(Base):
    """1-hour market regime classifications."""
    __tablename__ = 'regimes_1h'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), ForeignKey('instruments.symbol'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    regime = Column(String(20), nullable=False)  # trend_up, trend_down, etc.
    confidence = Column(Float)  # Confidence in regime classification
    features = Column(JSONB)  # Features used for regime classification
    
    # Relationships
    instrument = relationship("Instrument", back_populates="regimes")
    
    # Indexes
    __table_args__ = (
        Index('idx_regimes_symbol_timestamp', 'symbol', 'timestamp'),
    )


class ModelRegistry(Base):
    """Model registry for tracking trained models."""
    __tablename__ = 'model_registry'
    
    id = Column(String(50), primary_key=True)  # Model identifier
    name = Column(String(100), nullable=False)
    model_type = Column(String(50), nullable=False)
    horizon = Column(String(10), nullable=False)
    features = Column(JSONB, nullable=False)  # List of features used
    parameters = Column(JSONB)  # Model parameters
    metrics = Column(JSONB)  # Performance metrics
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=False)
    version = Column(String(20))


class WalkForwardRun(Base):
    """Walk-forward validation run records."""
    __tablename__ = 'walk_forward_runs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    model_id = Column(String(50), ForeignKey('model_registry.id'), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    train_window_days = Column(Integer)
    test_window_days = Column(Integer)
    metrics = Column(JSONB)  # Fold metrics
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    model = relationship("ModelRegistry")


class ModelLiveScore(Base):
    """Live model scoring records."""
    __tablename__ = 'model_live_scores'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    model_id = Column(String(50), ForeignKey('model_registry.id'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    horizon = Column(String(10), nullable=False)
    sharpe_ratio = Column(Float)
    sortino_ratio = Column(Float)
    max_drawdown = Column(Float)
    win_rate = Column(Float)
    profit_factor = Column(Float)
    calibration_error = Column(Float)
    signal_count = Column(Integer)
    
    # Relationships
    model = relationship("ModelRegistry")
    
    # Indexes
    __table_args__ = (
        Index('idx_model_scores_model_timestamp', 'model_id', 'timestamp'),
    )


class AccountSnapshot(Base):
    """Account state snapshots."""
    __tablename__ = 'account_snapshots'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)
    equity = Column(Float, nullable=False)
    cash = Column(Float, nullable=False)
    margin_used = Column(Float, nullable=False)
    margin_available = Column(Float, nullable=False)
    open_pnl = Column(Float, nullable=False)
    closed_pnl = Column(Float, nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_account_snapshots_timestamp', 'timestamp'),
    )


class DayState(Base):
    """Daily trading state for risk management."""
    __tablename__ = 'day_state'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(DateTime, nullable=False)  # UTC date
    opening_equity = Column(Float, nullable=False)
    daily_high_water_mark = Column(Float, nullable=False)
    eod_high_water_mark = Column(Float, nullable=False)
    can_trade = Column(Boolean, default=True)
    breach_reason = Column(Text)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_day_state_date', 'date'),
    )


class Signal(Base):
    """Trading signals generated by models."""
    __tablename__ = 'signals'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)
    model_id = Column(String(50), ForeignKey('model_registry.id'), nullable=False)
    symbol = Column(String(20), nullable=False)
    horizon = Column(String(10), nullable=False)
    side = Column(String(10), nullable=False)  # long, short, flat
    confidence = Column(Float, nullable=False)
    features = Column(JSONB)  # Features at signal time
    
    # Relationships
    model = relationship("ModelRegistry")
    
    # Indexes
    __table_args__ = (
        Index('idx_signals_timestamp_symbol', 'timestamp', 'symbol'),
        Index('idx_signals_model_timestamp', 'model_id', 'timestamp'),
    )


class Order(Base):
    """Trading orders."""
    __tablename__ = 'orders'
    
    id = Column(String(50), primary_key=True)  # Order ID from exchange
    timestamp = Column(DateTime, nullable=False)
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # long, short
    order_type = Column(String(20), nullable=False)  # market, limit, etc.
    quantity = Column(Float, nullable=False)
    price = Column(Float)
    stop_price = Column(Float)
    status = Column(String(20), nullable=False)  # pending, open, filled, etc.
    filled_qty = Column(Float, default=0.0)
    avg_fill_price = Column(Float)
    
    # Indexes
    __table_args__ = (
        Index('idx_orders_timestamp_symbol', 'timestamp', 'symbol'),
        Index('idx_orders_status', 'status'),
    )


class Fill(Base):
    """Order fills."""
    __tablename__ = 'fills'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(50), ForeignKey('orders.id'), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    fill_qty = Column(Float, nullable=False)
    fill_price = Column(Float, nullable=False)
    fee = Column(Float, default=0.0)
    fee_currency = Column(String(10))
    
    # Relationships
    order = relationship("Order")
    
    # Indexes
    __table_args__ = (
        Index('idx_fills_order_id', 'order_id'),
        Index('idx_fills_timestamp', 'timestamp'),
    )


class Position(Base):
    """Current positions."""
    __tablename__ = 'positions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)  # long, short, flat
    quantity = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    unrealized_pnl = Column(Float, nullable=False)
    realized_pnl = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_positions_symbol', 'symbol'),
    )