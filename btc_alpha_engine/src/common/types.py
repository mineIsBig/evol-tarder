# Type definitions for BTC Alpha Engine
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field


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
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class OrderType(Enum):
    """Order type enumeration."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class SignalType(Enum):
    """Signal type enumeration."""
    ENTRY = "entry"
    EXIT = "exit"
    REBALANCE = "rebalance"


class TimeInForce(Enum):
    """Time in force enumeration."""
    GTC = "GTC"  # Good Till Canceled
    IOC = "IOC"  # Immediate Or Cancel
    FOK = "FOK"  # Fill Or Kill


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
        return {
            "timestamp": self.timestamp.isoformat(),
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
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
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
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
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
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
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
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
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
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "buy_volume": self.buy_volume,
            "sell_volume": self.sell_volume,
            "buy_sell_ratio": self.buy_sell_ratio,
        }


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
    features: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not -1 <= self.side <= 1:
            raise ValueError(f"Side must be -1, 0, or 1, got {self.side}")
        if not 0 <= self.probability <= 1:
            raise ValueError(f"Probability must be between 0 and 1, got {self.probability}")


@dataclass
class Order:
    """Order structure."""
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
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Fill:
    """Fill/execution structure."""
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
    """Position structure."""
    timestamp: datetime
    symbol: str
    side: PositionSide
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0
    
    @property
    def is_flat(self) -> bool:
        return self.side == PositionSide.FLAT or self.quantity == 0
    
    @property
    def is_long(self) -> bool:
        return self.side == PositionSide.LONG
    
    @property
    def is_short(self) -> bool:
        return self.side == PositionSide.SHORT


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
    
    @property
    def total_pnl(self) -> float:
        return self.unrealized_pnl + self.realized_pnl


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
    
    def __post_init__(self):
        # Ensure date is at midnight UTC
        self.date = self.date.replace(hour=0, minute=0, second=0, microsecond=0)


@dataclass
class ModelMetrics:
    """Model performance metrics."""
    model_name: str
    horizon: int
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    num_predictions: int
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class WalkForwardResult:
    """Walk-forward validation result."""
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    model_name: str
    metrics: ModelMetrics
    predictions: List[Signal] = field(default_factory=list)
