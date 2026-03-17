"""Common types and enums for the trading engine."""
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import pandas as pd


class SignalSide(Enum):
    """Trading signal side."""
    LONG = 1
    SHORT = -1
    NEUTRAL = 0


class OrderType(Enum):
    """Order types."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderStatus(Enum):
    """Order status."""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class PositionSide(Enum):
    """Position side."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


@dataclass
class Signal:
    """Trading signal."""
    timestamp: datetime
    symbol: str
    side: SignalSide
    horizon: int  # hours
    probability: float
    confidence: float
    metadata: Dict[str, Any]


@dataclass
class Order:
    """Order representation."""
    id: str
    timestamp: datetime
    symbol: str
    side: str  # buy/sell
    order_type: OrderType
    quantity: float
    price: Optional[float]
    status: OrderStatus
    filled_quantity: float = 0.0
    avg_fill_price: float = 0.0
    metadata: Dict[str, Any] = None


@dataclass
class Fill:
    """Fill/execution record."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: str
    quantity: float
    price: float
    fee: float
    fee_asset: str


@dataclass
class Position:
    """Position state."""
    symbol: str
    side: PositionSide
    quantity: float
    entry_price: float
    unrealized_pnl: float
    realized_pnl: float
    timestamp: datetime


@dataclass
class AccountState:
    """Account state snapshot."""
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    open_positions: List[Position]
    open_orders: List[Order]
    daily_high_water_mark: float
    eod_high_water_mark: float
    opening_equity: float
    can_trade: bool
    breach_reason: Optional[str]


@dataclass
class MarketData:
    """Market data bar."""
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: float


@dataclass
class FeatureVector:
    """Feature vector for ML models."""
    timestamp: datetime
    symbol: str
    features: pd.Series
    feature_names: List[str]
