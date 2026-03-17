from typing import NamedTuple, Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class Signal(NamedTuple):
    timestamp: datetime
    symbol: str
    direction: int  # -1 for short, 0 for neutral, 1 for long
    confidence: float  # 0.0 to 1.0
    horizon: str  # e.g., "1h", "4h", "8h", "12h", "24h"
    model_id: str


class Order(NamedTuple):
    order_id: str
    timestamp: datetime
    symbol: str
    side: str  # "buy" or "sell"
    quantity: float
    price: float
    order_type: str  # "market", "limit"
    status: str  # "open", "filled", "cancelled"


class Fill(NamedTuple):
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: str
    quantity: float
    price: float
    fees: float


class Position(NamedTuple):
    symbol: str
    quantity: float
    entry_price: float
    timestamp: datetime
    unrealized_pnl: float


class AccountState(NamedTuple):
    timestamp: datetime
    equity: float
    cash: float
    positions: Dict[str, Position]
    open_orders: List[Order]
    daily_pnl: float
    daily_return: float
    can_trade: bool
    breach_reason: Optional[str]


class ModelPrediction(NamedTuple):
    timestamp: datetime
    symbol: str
    horizon: str
    prediction: float  # probability of positive return
    confidence: float
    model_id: str


class FeatureVector(NamedTuple):
    timestamp: datetime
    symbol: str
    features: Dict[str, float]


class Label(NamedTuple):
    timestamp: datetime
    symbol: str
    horizon: str
    return_label: float
    side_label: int  # -1, 0, 1
    mfe: float  # Maximum favorable excursion
    mae: float  # Maximum adverse excursion


class RiskState(NamedTuple):
    timestamp: datetime
    daily_loss_breached: bool
    eod_trailing_breached: bool
    current_drawdown: float
    daily_opening_equity: float
    eod_high_water_mark: float


class Regime(str, Enum):
    TREND_UP = "trend_up"
    TREND_DOWN = "trend_down"
    MEAN_REVERT = "mean_revert"
    CROWDED_LONG = "crowded_long"
    CROWDED_SHORT = "crowded_short"
    PANIC_FLUSH = "panic_flush"
    SQUEEZE = "squeeze"
    NEUTRAL = "neutral"


class DataSource(str, Enum):
    COINGLASS = "coinglass"
    HYPERLIQUID = "hyperliquid"
    PRICE = "price"
