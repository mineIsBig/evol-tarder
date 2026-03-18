"""Common types and data classes for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any


class Side(Enum):
    """Trade side."""
    BUY = 1
    SELL = -1
    NEUTRAL = 0


class PositionSide(Enum):
    """Position side."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class OrderStatus(Enum):
    """Order status."""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class SignalType(Enum):
    """Signal type."""
    ENTRY = "entry"
    EXIT = "exit"
    STOP = "stop"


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
    funding_rate: Optional[float] = None
    open_interest: Optional[float] = None
    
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
            "funding_rate": self.funding_rate,
            "open_interest": self.open_interest,
        }


@dataclass
class FundingData:
    """Funding rate data."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float


@dataclass
class OIData:
    """Open interest data."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float


@dataclass
class LiquidationData:
    """Liquidation data."""
    timestamp: datetime
    symbol: str
    side: str  # "long" or "short"
    quantity: float
    price: float


@dataclass
class LongShortData:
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


@dataclass
class Signal:
    """Trading signal."""
    timestamp: datetime
    symbol: str
    horizon: int
    side: int  # -1, 0, 1
    probability: float
    confidence: float
    model_name: str
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Order:
    """Order object."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: Side
    order_type: str
    quantity: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: Decimal = Decimal("0")
    avg_fill_price: Optional[Decimal] = None
    commission: Decimal = Decimal("0")
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Fill:
    """Fill/execution object."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: Side
    quantity: Decimal
    price: Decimal
    commission: Decimal = Decimal("0")
    fee_asset: str = "USD"


@dataclass
class Position:
    """Position object."""
    timestamp: datetime
    symbol: str
    side: PositionSide
    quantity: Decimal
    entry_price: Optional[Decimal] = None
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    margin_used: Decimal = Decimal("0")
    leverage: float = 1.0


@dataclass
class AccountState:
    """Account state object."""
    timestamp: datetime
    equity: Decimal
    cash: Decimal
    margin_used: Decimal
    margin_available: Decimal
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    can_trade: bool = True
    breach_reason: Optional[str] = None


@dataclass
class DayState:
    """Daily trading state for risk management."""
    date: datetime
    opening_equity: Decimal
    eod_high_water_mark: Decimal
    daily_loss_floor: Decimal
    eod_trailing_floor: Decimal
    can_trade: bool = True
    breach_reason: Optional[str] = None