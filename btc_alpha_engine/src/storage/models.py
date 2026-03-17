from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel, Relationship
from sqlalchemy import Column, DateTime, func


class Instrument(SQLModel, table=True):
    __tablename__ = "instruments"
    
    symbol: str = Field(primary_key=True)
    name: str
    base_currency: str
    exchange: str
    tick_size: float
    lot_size: float
    min_order_size: float
    max_leverage: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))
    updated_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()))


class PriceBars1h(SQLModel, table=True):
    __tablename__ = "price_bars_1h"
    
    timestamp: datetime = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: float
    trades: int
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class CgFunding1h(SQLModel, table=True):
    __tablename__ = "cg_funding_1h"
    
    timestamp: datetime = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    funding_rate: float
    funding_rate_high: float
    funding_rate_low: float
    funding_rate_open: float
    funding_rate_close: float
    volume: float
    notional: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class CgOi1h(SQLModel, table=True):
    __tablename__ = "cg_oi_1h"
    
    timestamp: datetime = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    open_interest: float
    open_interest_high: float
    open_interest_low: float
    open_interest_close: float
    volume: float
    notional: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class CgLiquidations1h(SQLModel, table=True):
    __tablename__ = "cg_liquidations_1h"
    
    timestamp: datetime = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    long_liquidation_amount: float
    long_liquidation_usd: float
    short_liquidation_amount: float
    short_liquidation_usd: float
    total_liquidation_amount: float
    total_liquidation_usd: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class CgLongShort1h(SQLModel, table=True):
    __tablename__ = "cg_long_short_1h"
    
    timestamp: datetime = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class CgTakerFlow1h(SQLModel, table=True):
    __tablename__ = "cg_taker_flow_1h"
    
    timestamp: datetime = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    taker_buy_volume: float
    taker_sell_volume: float
    taker_buy_notional: float
    taker_sell_notional: float
    taker_buy_ratio: float
    taker_sell_ratio: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class FeatureStore1h(SQLModel, table=True):
    __tablename__ = "feature_store_1h"
    
    timestamp: datetime = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    # Features will be stored as JSON or individual columns
    features_json: str  # JSON representation of all features
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class Labels1h(SQLModel, table=True):
    __tablename__ = "labels_1h"
    
    timestamp: datetime = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    horizon: str = Field(primary_key=True)  # e.g., "1h", "4h", "8h", "12h", "24h"
    return_label: float
    side_label: int  # -1, 0, 1
    mfe: float  # Maximum favorable excursion
    mae: float  # Maximum adverse excursion
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class Regimes1h(SQLModel, table=True):
    __tablename__ = "regimes_1h"
    
    timestamp: datetime = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    regime: str  # e.g., "trend_up", "trend_down", "mean_revert", etc.
    confidence: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class ModelRegistry(SQLModel, table=True):
    __tablename__ = "model_registry"
    
    model_id: str = Field(primary_key=True)
    name: str
    version: str
    model_type: str  # e.g., "logistic_regression", "lightgbm"
    hyperparameters: str  # JSON representation
    features: str  # JSON list of features used
    performance_metrics: str  # JSON representation
    is_active: bool = Field(default=True)
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))
    updated_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()))


class WalkForwardRuns(SQLModel, table=True):
    __tablename__ = "walk_forward_runs"
    
    run_id: str = Field(primary_key=True)
    model_id: str
    start_date: datetime
    end_date: datetime
    train_score: float
    test_score: float
    sharpe_ratio: float
    max_drawdown: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class ModelLiveScores(SQLModel, table=True):
    __tablename__ = "model_live_scores"
    
    timestamp: datetime = Field(primary_key=True)
    model_id: str = Field(primary_key=True)
    symbol: str = Field(primary_key=True)
    horizon: str = Field(primary_key=True)
    prediction: float
    confidence: float
    actual_return: Optional[float] = None
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class AccountSnapshots(SQLModel, table=True):
    __tablename__ = "account_snapshots"
    
    timestamp: datetime = Field(primary_key=True)
    equity: float
    cash: float
    positions_value: float
    total_pnl: float
    daily_pnl: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class DayState(SQLModel, table=True):
    __tablename__ = "day_state"
    
    date: datetime = Field(primary_key=True)
    opening_equity: float
    high_water_mark: float
    current_equity: float
    daily_pnl: float
    daily_return: float
    can_trade: bool = Field(default=True)
    breach_reason: Optional[str] = None
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))
    updated_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()))


class Signals(SQLModel, table=True):
    __tablename__ = "signals"
    
    signal_id: str = Field(primary_key=True)
    timestamp: datetime
    symbol: str
    direction: int  # -1, 0, 1
    confidence: float
    horizon: str
    model_id: str
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class Orders(SQLModel, table=True):
    __tablename__ = "orders"
    
    order_id: str = Field(primary_key=True)
    timestamp: datetime
    symbol: str
    side: str  # "buy", "sell"
    quantity: float
    price: float
    order_type: str  # "market", "limit"
    status: str  # "open", "filled", "cancelled"
    signal_id: Optional[str] = None
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))
    updated_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()))


class Fills(SQLModel, table=True):
    __tablename__ = "fills"
    
    fill_id: str = Field(primary_key=True)
    order_id: str
    timestamp: datetime
    symbol: str
    side: str  # "buy", "sell"
    quantity: float
    price: float
    fees: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))


class Positions(SQLModel, table=True):
    __tablename__ = "positions"
    
    position_id: str = Field(primary_key=True)
    symbol: str
    quantity: float
    entry_price: float
    timestamp: datetime
    unrealized_pnl: float
    created_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now()))
    updated_at: datetime = Field(sa_column=Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()))
