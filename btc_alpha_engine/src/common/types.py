from datetime import datetime
from typing import Optional, List, Dict, Any
from decimal import Decimal
from enum import Enum
from dataclasses import dataclass

@dataclass
class MarketData:
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: Optional[float] = None
    trades: Optional[int] = None

@dataclass
class FundingData:
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float

@dataclass
class OIData:
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float

@dataclass
class LiquidationData:
    timestamp: datetime
    symbol: str
    side: str  # long/short
    quantity: float
    price: float

@dataclass
class LongShortData:
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float

@dataclass
class TakerFlowData:
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float

@dataclass
class Signal:
    timestamp: datetime
    symbol: str
    horizon: int
    side: int  # -1, 0, 1
    probability: float
    confidence: float
    model_name: str
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class Position:
    timestamp: datetime
    symbol: str
    side: str  # long, short, flat
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0

@dataclass
class Order:
    order_id: str
    timestamp: datetime
    symbol: str
    side: str  # buy, sell
    order_type: str  # market, limit
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: str = "pending"  # pending, open, filled, cancelled
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    commission: float = 0.0
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class Fill:
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: str  # buy, sell
    quantity: float
    price: float
    commission: float = 0.0
    fee_asset: str = "USD"

@dataclass
class AccountState:
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    can_trade: bool = True
    breach_reason: Optional[str] = None

@dataclass
class DayState:
    date: datetime  # Date at 00:00 UTC
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None

@dataclass
class FeatureSet:
    timestamp: datetime
    symbol: str
    features: Dict[str, float]

@dataclass
class Label:
    timestamp: datetime
    symbol: str
    horizon: int
    forward_return: float
    ternary_label: int  # -1, 0, 1
    mfe: Optional[float] = None
    mae: Optional[float] = None

@dataclass
class ModelMetadata:
    model_name: str
    model_type: str
    horizon: int
    version: str
    feature_names: List[str]
    hyperparameters: Dict[str, Any]
    metrics: Optional[Dict[str, float]] = None
    is_active: bool = False
