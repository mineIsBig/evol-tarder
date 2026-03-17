"""Common types and data structures for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any, Union
import numpy as np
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
    STOP_MARKET = "stop_market"
    STOP_LIMIT = "stop_limit"


class OrderStatus(Enum):
    """Order status."""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class PositionSide(Enum):
    """Position side."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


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
    """Funding rate data."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: Optional[float] = None
    index_price: Optional[float] = None
    open_interest: Optional[float] = None


@dataclass
class OpenInterestData:
    """Open interest data."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: Optional[float] = None
    price: Optional[float] = None


@dataclass
class LiquidationData:
    """Liquidation data."""
    timestamp: datetime
    symbol: str
    side: str  # "long" or "short"
    quantity: float
    price: float
    usd_value: Optional[float] = None


@dataclass
class LongShortRatioData:
    """Long/short ratio data."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float


@dataclass
class TakerFlowData:
    """Taker buy/sell flow data."""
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
    horizon: int  # hours: 1, 4, 8, 12, 24
    side: SignalSide
    probability: float
    confidence: float
    model_name: str
    features: Optional[Dict[str, float]] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Order:
    """Order representation."""
    id: str
    timestamp: datetime
    symbol: str
    side: PositionSide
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
    """Fill/execution record."""
    id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: PositionSide
    quantity: float
    price: float
    commission: float
    fee_asset: str = "USD"


@dataclass
class Position:
    """Position representation."""
    symbol: str
    side: PositionSide
    quantity: float
    entry_price: float
    unrealized_pnl: float
    realized_pnl: float
    margin_used: float
    leverage: float
    last_update: datetime


@dataclass
class AccountState:
    """Account state snapshot."""
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float
    realized_pnl: float
    positions: Dict[str, Position]
    can_trade: bool
    breach_reason: Optional[str] = None


@dataclass
class DayState:
    """Daily trading state."""
    date: datetime
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool
    breach_reason: Optional[str] = None


@dataclass
class ModelMetrics:
    """Model performance metrics."""
    model_name: str
    horizon: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    sharpe_ratio: float
    max_drawdown: float
    calmar_ratio: float
    num_trades: int
    win_rate: float
    avg_return: float
    volatility: float


@dataclass
class WalkForwardFold:
    """Walk-forward validation fold."""
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    purge_start: Optional[datetime] = None
    embargo_end: Optional[datetime] = None


@dataclass
class RiskLimits:
    """Risk limit configuration."""
    daily_loss_limit: float = 0.05
    eod_trailing_loss_limit: float = 0.05
    max_position_size: float = 0.10
    max_leverage: float = 5.0
    min_equity_headroom: float = 0.02
    volatility_lookback: int = 24


# Type aliases
FeatureVector = Dict[str, Union[float, int, bool]]
FeatureMatrix = pd.DataFrame
LabelVector = pd.Series
ModelPrediction = np.ndarray
