from typing import Optional
from sqlmodel import Field, SQLModel, Column, DateTime, func
from datetime import datetime
from enum import Enum


class Instrument(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    symbol: str = Field(index=True, max_length=20)
    name: str = Field(max_length=100)
    base_currency: str = Field(max_length=10)
    quote_currency: str = Field(max_length=10)
    exchange: str = Field(max_length=50)
    tick_size: float
    lot_size: float
    min_order_size: float
    max_leverage: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": func.now()})


class PriceBar(SQLModel, table=True):
    __tablename__ = "price_bars_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    open: float
    high: float
    low: float
    close: float
    volume: float
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CGFunding(SQLModel, table=True):
    __tablename__ = "cg_funding_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    rate: float  # Funding rate
    predicted_rate: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CGOpenInterest(SQLModel, table=True):
    __tablename__ = "cg_oi_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    open_interest: float
    long_accounts: Optional[int] = None
    short_accounts: Optional[int] = None
    long_liquidations: Optional[float] = None
    short_liquidations: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CGLiquidations(SQLModel, table=True):
    __tablename__ = "cg_liquidations_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    long_liquidations: float
    short_liquidations: float
    long_liquidation_size: float
    short_liquidation_size: float
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CGLongShortRatio(SQLModel, table=True):
    __tablename__ = "cg_long_short_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    long_ratio: float
    short_ratio: float
    long_accounts: int
    short_accounts: int
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CGTakerFlow(SQLModel, table=True):
    __tablename__ = "cg_taker_flow_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    buy_volume: float
    sell_volume: float
    buy_ratio: float
    sell_ratio: float
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FeatureStore(SQLModel, table=True):
    __tablename__ = "feature_store_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    feature_name: str = Field(index=True, max_length=100)
    feature_value: float
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Label(SQLModel, table=True):
    __tablename__ = "labels_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    horizon: int  # hours
    return_value: float
    side_label: int  # -1, 0, 1
    mfe: Optional[float] = None  # Maximum favorable excursion
    mae: Optional[float] = None  # Maximum adverse excursion
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Regime(SQLModel, table=True):
    __tablename__ = "regimes_1h"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    regime_type: str = Field(max_length=50)  # trend_up, trend_down, mean_revert, etc.
    confidence: float  # 0.0 to 1.0
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ModelRegistry(SQLModel, table=True):
    __tablename__ = "model_registry"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    model_id: str = Field(index=True, unique=True, max_length=100)
    model_type: str = Field(max_length=50)  # sklearn, lightgbm, etc.
    model_class: str = Field(max_length=100)
    hyperparameters: str  # JSON string
    features_used: str  # JSON string
    horizon: int  # hours
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": func.now()})
    is_active: bool = Field(default=False)
    performance_metrics: Optional[str] = Field(default=None)  # JSON string


class WalkForwardRun(SQLModel, table=True):
    __tablename__ = "walk_forward_runs"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    model_id: str = Field(index=True, max_length=100)
    start_date: datetime
    end_date: datetime
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    metrics: str  # JSON string of performance metrics
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ModelLiveScore(SQLModel, table=True):
    __tablename__ = "model_live_scores"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    model_id: str = Field(index=True, max_length=100)
    timestamp: datetime = Field(index=True)
    horizon: int
    prediction: float
    actual_return: Optional[float] = None
    accuracy: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AccountSnapshot(SQLModel, table=True):
    __tablename__ = "account_snapshots"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    equity: float
    cash: float
    positions_value: float
    total_pnl: float
    daily_opening_equity: float
    eod_high_water_mark: float
    can_trade: bool
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DayState(SQLModel, table=True):
    __tablename__ = "day_state"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    date: datetime = Field(index=True)
    opening_equity: float
    high_water_mark: float
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": func.now()})


class Signal(SQLModel, table=True):
    __tablename__ = "signals"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(index=True)
    symbol: str = Field(index=True, max_length=20)
    horizon: int
    side: int  # -1, 0, 1
    confidence: float  # 0.0 to 1.0
    strength: float
    model_id: str = Field(max_length=100)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Order(SQLModel, table=True):
    __tablename__ = "orders"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: str = Field(index=True, unique=True, max_length=100)
    symbol: str = Field(index=True, max_length=20)
    side: int  # 1 for long, -1 for short
    quantity: float
    order_type: str = Field(max_length=20)
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: str = Field(max_length=20)
    timestamp: datetime = Field(index=True)
    filled_quantity: float = 0.0
    avg_fill_price: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": func.now()})


class Fill(SQLModel, table=True):
    __tablename__ = "fills"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    fill_id: str = Field(index=True, unique=True, max_length=100)
    order_id: str = Field(index=True, max_length=100)
    symbol: str = Field(index=True, max_length=20)
    side: int  # 1 for long, -1 for short
    quantity: float
    price: float
    timestamp: datetime = Field(index=True)
    fee: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Position(SQLModel, table=True):
    __tablename__ = "positions"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    symbol: str = Field(index=True, max_length=20)
    side: int  # 1 for long, -1 for short
    quantity: float
    entry_price: float
    current_price: float
    pnl: float
    timestamp: datetime = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": func.now()})
