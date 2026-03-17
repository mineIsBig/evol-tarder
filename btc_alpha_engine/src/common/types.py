"""Common types and enums for the trading engine."""from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
import numpy as np


class Side(Enum):
    """Trade side enumeration."""
    LONG = 1
    SHORT = -1
    FLAT = 0


class OrderType(Enum):
    """Order type enumeration."""
    MARKET = "market"
    LIMIT = "limit"
    STOP_MARKET = "stop_market"
    STOP_LIMIT = "stop_limit"


class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class SignalStrength(Enum):
    """Signal strength enumeration."""
    STRONG_BUY = 2
    BUY = 1
    NEUTRAL = 0
    SELL = -1
    STRONG_SELL = -2


@dataclass
class PriceBar:
    """Price bar data structure."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    symbol: str = "BTC"


@dataclass
class FundingData:
    """Funding rate data structure."""
    timestamp: datetime
    funding_rate: float
    predicted_rate: Optional[float] = None
    symbol: str = "BTC"


@dataclass
class OpenInterestData:
    """Open interest data structure."""
    timestamp: datetime
    open_interest: float
    oi_change_1h: Optional[float] = None
    symbol: str = "BTC"


@dataclass
class LiquidationData:
    """Liquidation data structure."""
    timestamp: datetime
    long_liquidations: float
    short_liquidations: float
    symbol: str = "BTC"


@dataclass
class LongShortRatio:
    """Long/short ratio data structure."""
    timestamp: datetime
    long_ratio: float
    short_ratio: float
    long_account_ratio: Optional[float] = None
    short_account_ratio: Optional[float] = None
    symbol: str = "BTC"


@dataclass
class TakerFlowData:
    """Taker buy/sell flow data structure."""
    timestamp: datetime
    buy_volume: float
    sell_volume: float
    buy_ratio: Optional[float] = None
    symbol: str = "BTC"


@dataclass
class Signal:
    """Trading signal data structure."""
    timestamp: datetime
    horizon: int  # hours: 1, 4, 8, 12, 24
    side: Side
    strength: float  # -1.0 to 1.0
    confidence: float  # 0.0 to 1.0
    model_name: str
    features: Optional[Dict[str, float]] = None


@dataclass
class Order:
    """Order data structure."""
    id: str
    timestamp: datetime
    symbol: str
    side: Side
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None


@dataclass
class Fill:
    """Fill data structure."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: Side
    quantity: float
    price: float
    fee: float


@dataclass
class Position:
    """Position data structure."""
    symbol: str
    side: Side
    quantity: float
    avg_entry_price: float
    unrealized_pnl: float
    realized_pnl: float
    timestamp: datetime


@dataclass
class AccountState:
    """Account state data structure."""
    timestamp: datetime
    equity: float
    cash: float
    buying_power: float
    day_opening_equity: float
    eod_high_water_mark: float
    can_trade: bool
    breach_reason: Optional[str] = None


@dataclass
class ModelPrediction:
    """Model prediction data structure."""
    model_name: str
    horizon: int
    timestamp: datetime
    probability_long: float
    probability_short: float
    probability_neutral: float
    features_used: List[str]


Horizons = [1, 4, 8, 12, 24]
