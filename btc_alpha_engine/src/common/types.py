"""Common type definitions for BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any, NamedTuple
from dataclasses import dataclass

import pandas as pd


class Side(Enum):
    """Trade side enumeration."""
    BUY = 1
    SELL = -1
    NEUTRAL = 0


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
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class PositionSide(Enum):
    """Position side enumeration."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class SignalType(Enum):
    """Signal type enumeration."""
    ENTRY = "entry"
    EXIT = "exit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"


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
    mark_price: Optional[float] = None
    index_price: Optional[float] = None
    open_interest: Optional[float] = None


@dataclass
class OpenInterestData:
    """Open interest data point."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: Optional[float] = None
    price: Optional[float] = None


@dataclass
class LiquidationData:
    """Liquidation data point."""
    timestamp: datetime
    symbol: str
    side: str  # "long" or "short"
    quantity: float
    price: float
    usd_value: Optional[float] = None


@dataclass
class LongShortData:
    """Long/short ratio data point."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float


@dataclass
class TakerFlowData:
    """Taker buy/sell flow data point."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float
    buy_notional: Optional[float] = None
    sell_notional: Optional[float] = None


@dataclass
class Signal:
    """Trading signal."""
    timestamp: datetime
    symbol: str
    horizon: int  # 1, 4, 8, 12, 24 hours
    side: Side
    probability: float
    confidence: float
    model_name: str
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Order:
    """Order representation."""
    order_id: str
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
    commission: float = 0.0
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Fill:
    """Fill/execution representation."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: Side
    quantity: float
    price: float
    commission: float = 0.0
    fee_asset: str = "USD"


@dataclass
class Position:
    """Position representation."""
    timestamp: datetime
    symbol: str
    side: PositionSide
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0


@dataclass
class AccountState:
    """Account state snapshot."""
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
    """Daily trading state for risk management."""
    date: datetime
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None


@dataclass
class ModelPrediction:
    """Model prediction result."""
    model_name: str
    horizon: int
    prediction: float  # -1 to 1
    probability: float
    confidence: float
    feature_importance: Optional[Dict[str, float]] = None


@dataclass
class WalkForwardFold:
    """Walk-forward validation fold."""
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    purge_start: Optional[datetime] = None
    purge_end: Optional[datetime] = None


@dataclass
class RiskLimits:
    """Risk limit configuration."""
    daily_loss_limit: float = 0.05
    eod_trailing_loss_limit: float = 0.05
    max_position_size: float = 0.1
    max_leverage: float = 5.0
    min_equity_headroom: float = 0.02
    volatility_lookback: int = 24


# Type aliases
FeatureDict = Dict[str, float]
FeatureVector = List[float]
TimeSeriesData = pd.DataFrame
