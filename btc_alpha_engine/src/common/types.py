"""Common types and data structures for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any, Union
import pandas as pd


class SignalSide(Enum):
    """Signal side enumeration."""
    SHORT = -1
    NEUTRAL = 0
    LONG = 1


class OrderSide(Enum):
    """Order side enumeration."""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """Order type enumeration."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class PositionSide(Enum):
    """Position side enumeration."""
    FLAT = "flat"
    LONG = "long"
    SHORT = "short"


@dataclass
class MarketData:
    """Market data point."""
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
    """Funding rate data point."""
    timestamp: datetime
    symbol: str
    funding_rate: float


@dataclass
class OpenInterestData:
    """Open interest data point."""
    timestamp: datetime
    symbol: str
    open_interest: float


@dataclass
class LiquidationData:
    """Liquidation data point."""
    timestamp: datetime
    symbol: str
    side: str
    quantity: float
    price: float


@dataclass
class LongShortData:
    """Long/short ratio data point."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float


@dataclass
class TakerFlowData:
    """Taker buy/sell flow data point."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float


@dataclass
class Signal:
    """Trading signal."""
    timestamp: datetime
    symbol: str
    horizon: int
    side: SignalSide
    probability: float
    confidence: float
    model_name: str


@dataclass
class Order:
    """Order representation."""
    order_id: str
    symbol: str
    timestamp: datetime
    side: OrderSide
    order_type: OrderType
    quantity: Decimal


@dataclass
class Fill:
    """Fill/execution record."""
    fill_id: str
    order_id: str
    symbol: str
    timestamp: datetime
    side: OrderSide
    quantity: Decimal
    price: Decimal


@dataclass
class Position:
    """Position representation."""
    symbol: str
    timestamp: datetime
    side: PositionSide
    quantity: Decimal


@dataclass
class AccountState:
    """Account state snapshot."""
    timestamp: datetime
    equity: Decimal
    cash: Decimal
    margin_used: Decimal
    margin_available: Decimal
    can_trade: bool = True


@dataclass
class DayState:
    """Daily trading state for risk management."""
    date: datetime
    opening_equity: Decimal
    eod_high_water_mark: Decimal
    daily_loss_floor: Decimal
    eod_trailing_floor: Decimal
    can_trade: bool = True


@dataclass
class ModelPrediction:
    """Model prediction result."""
    timestamp: datetime
    symbol: str
    horizon: int
    prediction: float
    probability: float
    confidence: float
    model_name: str


@dataclass
class WalkForwardFold:
    """Walk-forward validation fold."""
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime


@dataclass
class RiskCheck:
    """Risk check result."""
    passed: bool
    reason: Optional[str] = None
    severity: Optional[str] = None
