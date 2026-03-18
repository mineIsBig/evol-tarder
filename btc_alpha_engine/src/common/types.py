"""Common types and data structures for BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any, NamedTuple
from dataclasses import dataclass, field


class Side(Enum):
    """Trade side enumeration."""
    BUY = 1
    SELL = -1
    NEUTRAL = 0
    
    @classmethod
    def from_str(cls, s: str) -> "Side":
        s = s.upper()
        if s in ("BUY", "LONG", "B"):
            return cls.BUY
        elif s in ("SELL", "SHORT", "S"):
            return cls.SELL
        return cls.NEUTRAL
    
    def to_str(self) -> str:
        if self == Side.BUY:
            return "buy"
        elif self == Side.SELL:
            return "sell"
        return "neutral"


class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class PositionSide(Enum):
    """Position side enumeration."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class SignalType(Enum):
    """Signal type enumeration."""
    ENTRY = "entry"
    EXIT = "exit"
    HOLD = "hold"


class TimeHorizon(Enum):
    """Prediction time horizons in hours."""
    H1 = 1
    H4 = 4
    H8 = 8
    H12 = 12
    H24 = 24
    
    @classmethod
    def all_horizons(cls) -> List[int]:
        return [1, 4, 8, 12, 24]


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
        return {
            "timestamp": self.timestamp.isoformat(),
            "symbol": self.symbol,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
        }


@dataclass
class FundingData:
    """CoinGlass funding rate data."""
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
    """CoinGlass open interest data."""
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
    """CoinGlass liquidation data."""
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
    """CoinGlass long/short ratio data."""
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
    """CoinGlass taker buy/sell flow data."""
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
    horizon: int  # hours
    side: Side
    probability: float  # 0.0 to 1.0
    confidence: float  # model confidence 0.0 to 1.0
    model_name: str
    model_version: str
    features: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_long(self) -> bool:
        return self.side == Side.BUY
    
    @property
    def is_short(self) -> bool:
        return self.side == Side.SELL
    
    @property
    def is_neutral(self) -> bool:
        return self.side == Side.NEUTRAL


@dataclass
class Order:
    """Order structure."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: Side
    order_type: str  # "market", "limit", etc.
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    commission: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_filled(self) -> bool:
        return self.status == OrderStatus.FILLED
    
    @property
    def is_open(self) -> bool:
        return self.status in (OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED)
    
    @property
    def remaining_quantity(self) -> float:
        return self.quantity - self.filled_quantity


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
    
    @property
    def value(self) -> float:
        return self.quantity * self.price


@dataclass
class Position:
    """Position structure."""
    symbol: str
    side: PositionSide
    quantity: float
    entry_price: float
    entry_time: datetime
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0
    
    @property
    def is_long(self) -> bool:
        return self.side == PositionSide.LONG
    
    @property
    def is_short(self) -> bool:
        return self.side == PositionSide.SHORT
    
    @property
    def is_flat(self) -> bool:
        return self.side == PositionSide.FLAT or self.quantity == 0
    
    def update_unrealized_pnl(self, current_price: float) -> float:
        if self.is_long:
            self.unrealized_pnl = (current_price - self.entry_price) * self.quantity
        elif self.is_short:
            self.unrealized_pnl = (self.entry_price - current_price) * self.quantity
        else:
            self.unrealized_pnl = 0.0
        return self.unrealized_pnl


@dataclass
class AccountState:
    """Account state for risk management."""
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float
    realized_pnl: float
    can_trade: bool = True
    breach_reason: Optional[str] = None
    
    @property
    def total_value(self) -> float:
        return self.equity
    
    @property
    def buying_power(self) -> float:
        return self.margin_available


@dataclass
class DayRiskState:
    """Daily risk state."""
    date: datetime  # 00:00 UTC
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None
    
    def check_breach(self, current_equity: float) -> Optional[str]:
        """Check if current equity breaches any risk limit."""
        if current_equity < self.daily_loss_floor:
            return f"Daily loss limit breached: {current_equity:.2f} < {self.daily_loss_floor:.2f}"
        if current_equity < self.eod_trailing_floor:
            return f"EOD trailing limit breached: {current_equity:.2f} < {self.eod_trailing_floor:.2f}"
        return None


# Type aliases
FeatureDict = Dict[str, float]
ModelFeatures = Dict[str, List[float]]


class ModelPrediction(NamedTuple):
    """Model prediction result."""
    model_name: str
    horizon: int
    probability: float
    prediction: int  # -1, 0, 1
    confidence: float
    feature_importance: Optional[Dict[str, float]] = None


class WalkForwardFold(NamedTuple):
    """Walk-forward fold definition."""
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    purge_start: datetime
    purge_end: datetime
