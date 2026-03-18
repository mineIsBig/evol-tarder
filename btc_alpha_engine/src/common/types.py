"""
Common types and data structures for BTC Alpha Engine.
"""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Union

import numpy as np


class Side(Enum):
    """Trade side enumeration."""
    BUY = 1
    SELL = -1
    NEUTRAL = 0


class PositionSide(Enum):
    """Position side enumeration."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELED = "canceled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class OrderType(Enum):
    """Order type enumeration."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class SignalType(Enum):
    """Signal type enumeration."""
    STRONG_LONG = 1.0
    MODERATE_LONG = 0.5
    NEUTRAL = 0.0
    MODERATE_SHORT = -0.5
    STRONG_SHORT = -1.0


@dataclass
class MarketData:
    """Base market data structure."""
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: Optional[float] = None
    trades: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "timestamp": self.timestamp,
            "symbol": self.symbol,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "quote_volume": self.quote_volume,
            "trades": self.trades,
        }


@dataclass
class FundingData:
    """Funding rate data structure."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float
    
    def dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "symbol": self.symbol,
            "funding_rate": self.funding_rate,
            "mark_price": self.mark_price,
            "index_price": self.index_price,
            "open_interest": self.open_interest,
        }


@dataclass
class OIData:
    """Open interest data structure."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float
    
    def dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "symbol": self.symbol,
            "open_interest": self.open_interest,
            "volume": self.volume,
            "price": self.price,
        }


@dataclass
class LiquidationData:
    """Liquidation data structure."""
    timestamp: datetime
    symbol: str
    side: str  # "long" or "short"
    quantity: float
    price: float
    
    def dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "symbol": self.symbol,
            "side": self.side,
            "quantity": self.quantity,
            "price": self.price,
        }


@dataclass
class LongShortData:
    """Long/short ratio data structure."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float
    
    def dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "symbol": self.symbol,
            "long_short_ratio": self.long_short_ratio,
            "long_account_pct": self.long_account_pct,
            "short_account_pct": self.short_account_pct,
            "long_position_pct": self.long_position_pct,
            "short_position_pct": self.short_position_pct,
        }


@dataclass
class TakerFlowData:
    """Taker buy/sell flow data structure."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float
    
    def dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "symbol": self.symbol,
            "buy_volume": self.buy_volume,
            "sell_volume": self.sell_volume,
            "buy_sell_ratio": self.buy_sell_ratio,
        }


@dataclass
class Order:
    """Order data structure."""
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
    """Fill/execution data structure."""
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
    """Position data structure."""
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
class Signal:
    """Trading signal data structure."""
    timestamp: datetime
    symbol: str
    horizon: int  # 1, 4, 8, 12, 24 hours
    side: Side
    probability: float  # 0.0 to 1.0
    confidence: float  # Model confidence
    model_name: str
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class AccountState:
    """Account state data structure."""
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
class RiskState:
    """Risk state data structure."""
    date: datetime
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None


@dataclass
class ModelMetrics:
    """Model performance metrics."""
    model_name: str
    horizon: int
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    calibration_error: float
    num_predictions: int
    last_updated: datetime


@dataclass
class WalkForwardFold:
    """Walk-forward validation fold."""
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    purge_start: datetime
    purge_end: datetime
    embargo_start: Optional[datetime] = None
    embargo_end: Optional[datetime] = None
