"""Core types and data structures for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any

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
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderStatus(Enum):
    """Order status."""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIAL = "partial"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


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
    side: str
    quantity: float
    price: float
    usd_value: Optional[float] = None


@dataclass
class LongShortRatio:
    """Long/short ratio data."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float


@dataclass
class TakerFlow:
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
    side: SignalSide
    confidence: float
    horizon: str
    model_id: str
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
    """Fill/execution data."""
    id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: PositionSide
    quantity: float
    price: float
    commission: float = 0.0
    fee_asset: Optional[str] = None


@dataclass
class Position:
    """Position data."""
    symbol: str
    side: PositionSide
    quantity: float
    entry_price: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0
    timestamp: Optional[datetime] = None


@dataclass
class AccountState:
    """Account state snapshot."""
    timestamp: datetime
    equity: float
    cash: float
    buying_power: float
    margin_used: float
    unrealized_pnl: float
    realized_pnl: float
    positions: Dict[str, Position]
    can_trade: bool = True
    breach_reason: Optional[str] = None


@dataclass
class DayState:
    """Daily trading state."""
    date: datetime
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    breach_occurred: bool = False
    breach_reason: Optional[str] = None
    can_trade: bool = True


@dataclass
class ModelMetrics:
    """Model performance metrics."""
    model_id: str
    horizon: str
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    calibration_error: float
    oos_score: float
    last_updated: datetime


@dataclass
class WalkForwardFold:
    """Walk-forward validation fold."""
    fold_id: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    purge_start: Optional[datetime] = None
    embargo_end: Optional[datetime] = None


@dataclass
class FeatureVector:
    """Feature vector for model input."""
    timestamp: datetime
    symbol: str
    features: Dict[str, float]
    feature_names: List[str]


@dataclass
class Label:
    """Label for supervised learning."""
    timestamp: datetime
    symbol: str
    horizon: str
    return_1h: float
    return_4h: float
    return_8h: float
    return_12h: float
    return_24h: float
    side_label: int
    mfe: Optional[float] = None
    mae: Optional[float] = None
    meta_label: Optional[int] = None