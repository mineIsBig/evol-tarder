"""Common types and data structures for BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class Side(Enum):
    """Trade side enumeration."""
    SELL = -1
    NEUTRAL = 0
    BUY = 1


class PositionSide(Enum):
    """Position side enumeration."""
    SHORT = -1
    FLAT = 0
    LONG = 1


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


class SignalType(Enum):
    """Signal type enumeration."""
    LONG = 1
    SHORT = -1
    NEUTRAL = 0


class TimeInForce(Enum):
    """Time in force enumeration."""
    GTC = "Gtc"  # Good till cancelled
    IOC = "Ioc"  # Immediate or cancel
    FOK = "Fok"  # Fill or kill


class MarketData(BaseModel):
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
        return self.model_dump()


class FundingData(BaseModel):
    """Funding rate data."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float


class OIData(BaseModel):
    """Open interest data."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float


class LiquidationData(BaseModel):
    """Liquidation data."""
    timestamp: datetime
    symbol: str
    side: str  # "long" or "short"
    quantity: float
    price: float


class LongShortData(BaseModel):
    """Long/short ratio data."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float


class TakerFlowData(BaseModel):
    """Taker buy/sell flow data."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float


class Order(BaseModel):
    """Order data structure."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: Side
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: TimeInForce = TimeInForce.GTC
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    commission: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Fill(BaseModel):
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


class Position(BaseModel):
    """Position data structure."""
    timestamp: datetime
    symbol: str
    side: str  # "long", "short", "flat"
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0

    @property
    def is_long(self) -> bool:
        """Check if position is long."""
        return self.side == "long" and self.quantity > 0

    @property
    def is_short(self) -> bool:
        """Check if position is short."""
        return self.side == "short" and self.quantity > 0

    @property
    def is_flat(self) -> bool:
        """Check if position is flat."""
        return self.quantity == 0 or self.side == "flat"


class AccountState(BaseModel):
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


class Signal(BaseModel):
    """Trading signal data structure."""
    timestamp: datetime
    symbol: str
    horizon: int  # 1, 4, 8, 12, 24 hours
    side: int  # -1, 0, 1
    probability: float
    confidence: float
    model_name: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DayState(BaseModel):
    """Daily trading state for risk management."""
    date: datetime
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None


class ModelMetrics(BaseModel):
    """Model performance metrics."""
    model_name: str
    model_version: str
    horizon: int
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    num_predictions: int
    created_at: datetime


class WalkForwardFold(BaseModel):
    """Walk-forward validation fold."""
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    purge_start: datetime
    purge_end: datetime
    embargo_start: datetime
    embargo_end: datetime
