"""Common types and data structures for BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class Side(Enum):
    BUY = 1
    SELL = -1
    HOLD = 0


class PositionSide(Enum):
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class OrderStatus(Enum):
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class SignalType(Enum):
    LONG = 1
    SHORT = -1
    NEUTRAL = 0


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class MarketData(BaseModel):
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
        return self.model_dump()


class FundingData(BaseModel):
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float


class OIData(BaseModel):
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float


class LiquidationData(BaseModel):
    timestamp: datetime
    symbol: str
    side: str  # "long" or "short"
    quantity: float
    price: float


class LongShortData(BaseModel):
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float


class TakerFlowData(BaseModel):
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float


class Signal(BaseModel):
    timestamp: datetime
    symbol: str
    horizon: int
    side: int  # -1, 0, 1
    probability: float
    confidence: float
    model_name: str
    metadata: Optional[Dict[str, Any]] = None


class Order(BaseModel):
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


class Fill(BaseModel):
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: int
    quantity: float
    price: float
    commission: float = 0.0


class Position(BaseModel):
    symbol: str
    side: str
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0


class AccountState(BaseModel):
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
    date: datetime
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None


class ModelMetrics(BaseModel):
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
