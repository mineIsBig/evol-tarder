"""Common types and data structures for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional


class Side(Enum):
    """Trade side enumeration."""
    BUY = 1
    SELL = -1
    HOLD = 0


class PositionSide(Enum):
    """Position side enumeration."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class SignalType(Enum):
    """Signal type enumeration."""
    LONG = 1
    SHORT = -1
    NEUTRAL = 0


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


@dataclass
class OIData:
    """Open interest data structure."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float


@dataclass
class LiquidationData:
    """Liquidation data structure."""
    timestamp: datetime
    symbol: str
    side: str  # "long" or "short"
    quantity: float
    price: float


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


@dataclass
class TakerFlowData:
    """Taker buy/sell flow data structure."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float


@dataclass
class Signal:
    """Trading signal structure."""
    timestamp: datetime
    symbol: str
    horizon: int  # 1, 4, 8, 12, 24 hours
    side: int  # -1, 0, 1
    probability: float
    confidence: float
    model_name: str
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Order:
    """Order structure."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: int  # -1, 0, 1
    order_type: str
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: str = "pending"
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    commission: float = 0.0


@dataclass
class Fill:
    """Fill/execution structure."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: int
    quantity: float
    price: float
    commission: float = 0.0


@dataclass
class Position:
    """Position structure."""
    symbol: str
    side: str  # "long", "short", "flat"
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0


@dataclass
class AccountState:
    """Account state structure."""
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    can_trade: bool = True
    breach_reason: Optional[str] = None
