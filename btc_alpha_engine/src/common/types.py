"""Common type definitions for the BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Union
from dataclasses import dataclass
from pydantic import BaseModel


class Side(Enum):
    """Order/position side."""
    BUY = 1
    SELL = -1
    FLAT = 0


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
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class PositionSide(Enum):
    """Position side."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class MarketRegime(Enum):
    """Market regimes."""
    TREND_UP = "trend_up"
    TREND_DOWN = "trend_down"
    MEAN_REVERT = "mean_revert"
    CROWDED_LONG = "crowded_long"
    CROWDED_SHORT = "crowded_short"
    PANIC_FLUSH = "panic_flush"
    SQUEEZE = "squeeze"
    NEUTRAL = "neutral"


@dataclass
class MarketData:
    """Generic market data structure."""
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
    side: str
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


class Signal(BaseModel):
    """Trading signal."""
    timestamp: datetime
    symbol: str
    horizon: int
    side: Side
    probability: float
    confidence: float
    model_name: str
    features: Optional[Dict[str, float]] = None


class Position(BaseModel):
    """Position."""
    timestamp: datetime
    symbol: str
    side: PositionSide
    quantity: float
    entry_price: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0


class Order(BaseModel):
    """Order."""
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


class Fill(BaseModel):
    """Fill/execution."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: Side
    quantity: float
    price: float
    commission: float = 0.0
    fee_asset: str = "USD"


class AccountState(BaseModel):
    """Account state."""
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    can_trade: bool = True
    breach_reason: Optional[str] = None


class RiskMetrics(BaseModel):
    """Risk metrics."""
    timestamp: datetime
    daily_return: float
    daily_volatility: float
    sharpe_ratio: float
    max_drawdown: float
    value_at_risk: float
    expected_shortfall: float


class FeatureImportance(BaseModel):
    """Feature importance."""
    feature_name: str
    importance: float
    rank: int


class ModelMetrics(BaseModel):
    """Model performance metrics."""
    model_name: str
    horizon: int
    samples: int
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    calmar_ratio: float
    mfe: float
    mae: float
