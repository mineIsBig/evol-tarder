"""Common data types and enumerations for BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from pydantic import BaseModel


class Side(Enum):
    """Order side enumeration."""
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


@dataclass
class FundingData(MarketData):
    """Funding rate data structure."""
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float


@dataclass
class OIData(MarketData):
    """Open interest data structure."""
    open_interest: float
    price: float


@dataclass
class LiquidationData:
    """Liquidation data structure."""
    timestamp: datetime
    symbol: str
    side: str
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


class Signal(BaseModel):
    """Trading signal model."""
    timestamp: datetime
    symbol: str
    horizon: int
    side: int
    probability: float
    confidence: float
    model_name: str
    metadata: Optional[Dict[str, Any]] = None


class Position(BaseModel):
    """Position model."""
    timestamp: datetime
    symbol: str
    side: str
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0


class Order(BaseModel):
    """Order model."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: int
    order_type: str
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: str = "pending"
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    commission: float = 0.0
    metadata: Optional[Dict[str, Any]] = None


class Fill(BaseModel):
    """Fill model."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: int
    quantity: float
    price: float
    commission: float = 0.0
    fee_asset: str = "USD"


class AccountState(BaseModel):
    """Account state model."""
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    can_trade: bool = True
    breach_reason: Optional[str] = None


class DayState(BaseModel):
    """Daily trading state model."""
    date: datetime
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None
