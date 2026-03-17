"""Common types and enums for BTC Alpha Engine."""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, TypedDict

import pandas as pd


class Side(Enum):
    """Trade side."""
    LONG = 1
    SHORT = -1
    FLAT = 0


class OrderType(Enum):
    """Order types."""
    MARKET = "market"
    LIMIT = "limit"
    STOP_MARKET = "stop_market"
    STOP_LIMIT = "stop_limit"


class OrderStatus(Enum):
    """Order status."""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIAL = "partial"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    ERROR = "error"


class SignalType(Enum):
    """Signal types."""
    ENTRY = "entry"
    EXIT = "exit"
    STOP = "stop"
    TAKE_PROFIT = "take_profit"


class ModelType(Enum):
    """Model types."""
    LOGISTIC_REGRESSION = "logistic_regression"
    LIGHTGBM = "lightgbm"
    RANDOM_FOREST = "random_forest"
    REGIME_GATE = "regime_gate"
    SEQUENCE = "sequence"


class Regime(Enum):
    """Market regimes."""
    TREND_UP = "trend_up"
    TREND_DOWN = "trend_down"
    MEAN_REVERT = "mean_revert"
    CROWDED_LONG = "crowded_long"
    CROWDED_SHORT = "crowded_short"
    PANIC_FLUSH = "panic_flush"
    SQUEEZE = "squeeze"
    UNKNOWN = "unknown"


class RiskStatus(Enum):
    """Risk status."""
    OK = "ok"
    WARNING = "warning"
    BREACH = "breach"
    KILL_SWITCH = "kill_switch"


class TradingMode(Enum):
    """Trading mode."""
    BACKTEST = "backtest"
    PAPER = "paper"
    SHADOW = "shadow"
    LIVE = "live"


class TimeHorizon(Enum):
    """Prediction horizons."""
    H1 = 1
    H4 = 4
    H8 = 8
    H12 = 12
    H24 = 24


# TypedDict definitions
class PriceBar(TypedDict):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class FundingData(TypedDict):
    timestamp: datetime
    funding_rate: float
    predicted_rate: Optional[float]
    payment_interval: Optional[int]


class OpenInterestData(TypedDict):
    timestamp: datetime
    open_interest: float
    oi_change_1h: Optional[float]
    oi_change_4h: Optional[float]
    oi_change_24h: Optional[float]


class LiquidationData(TypedDict):
    timestamp: datetime
    long_liquidations: float
    short_liquidations: float
    total_liquidations: float


class LongShortRatioData(TypedDict):
    timestamp: datetime
    long_ratio: float
    short_ratio: float
    long_short_ratio: float
    top_trader_long_ratio: Optional[float]
    top_trader_short_ratio: Optional[float]


class TakerFlowData(TypedDict):
    timestamp: datetime
    buy_volume: float
    sell_volume: float
    taker_buy_ratio: float
    taker_sell_ratio: float


class Signal(TypedDict):
    timestamp: datetime
    horizon: TimeHorizon
    side: Side
    confidence: float
    model_id: str
    features: Optional[Dict[str, Any]]


class Order(TypedDict):
    order_id: str
    timestamp: datetime
    symbol: str
    side: Side
    order_type: OrderType
    quantity: float
    price: Optional[float]
    stop_price: Optional[float]
    status: OrderStatus
    filled_qty: float
    avg_fill_price: Optional[float]


class Position(TypedDict):
    symbol: str
    side: Side
    quantity: float
    entry_price: float
    unrealized_pnl: float
    realized_pnl: float
    timestamp: datetime


class AccountState(TypedDict):
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    open_pnl: float
    closed_pnl: float
    daily_high_water_mark: float
    eod_high_water_mark: float
    opening_equity: float
    can_trade: bool
    breach_reason: Optional[str]


class ModelScore(TypedDict):
    model_id: str
    horizon: TimeHorizon
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    calibration_error: float
    last_updated: datetime


# Type aliases
FeatureVector = Dict[str, float]
FeatureMatrix = pd.DataFrame
LabelVector = pd.Series
Timestamp = datetime
Money = Decimal