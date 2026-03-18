"""Common types and data structures for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd


class Side(Enum):
    """Trade side enumeration."""
    BUY = 1
    SELL = -1
    FLAT = 0


class SignalType(Enum):
    """Signal type enumeration."""
    LONG = 1
    SHORT = -1
    NEUTRAL = 0


class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIAL = "partial"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class PositionSide(Enum):
    """Position side enumeration."""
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
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "symbol": self.symbol,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
        }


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
    side: str  # long or short
    quantity: float
    price: float
    usd_value: Optional[float] = None


@dataclass
class LongShortRatioData:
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
    side: SignalType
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
    order_type: str  # market, limit, etc.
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
    date: datetime  # Date at 00:00 UTC
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None


@dataclass
class ModelPrediction:
    """Model prediction output."""
    timestamp: datetime
    model_name: str
    horizon: int
    prediction: float  # -1 to 1
    probability: float
    confidence: float
    features_used: List[str]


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


Horizons = [1, 4, 8, 12, 24]
