"""Common type definitions for BTC Alpha Engine."""
from datetime import datetime
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum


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


@dataclass
class FundingData(MarketData):
    """Funding rate data."""
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float


@dataclass
class OIData(MarketData):
    """Open interest data."""
    open_interest: float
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
class FeatureSet:
    """Feature set for model training."""
    timestamp: datetime
    symbol: str
    features: Dict[str, float]
    

@dataclass
class Label:
    """Label for model training."""
    timestamp: datetime
    symbol: str
    horizon: int  # hours
    forward_return: float
    ternary_label: int  # -1, 0, 1
    mfe: Optional[float] = None
    mae: Optional[float] = None


class OrderSide(Enum):
    """Order side enum."""
    BUY = "buy"
    SELL = "sell"
    

class OrderType(Enum):
    """Order type enum."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class PositionSide(Enum):
    """Position side enum."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class SignalSide(Enum):
    """Signal side enum."""
    LONG = 1
    NEUTRAL = 0
    SHORT = -1


class RiskBreachReason(Enum):
    """Risk breach reason enum."""
    DAILY_LOSS_LIMIT = "daily_loss_limit"
    EOD_TRAILING_LOSS_LIMIT = "eod_trailing_loss_limit"
    MAX_DRAWDOWN = "max_drawdown"
    POSITION_LIMIT = "position_limit"


class ModelStatus(Enum):
    """Model status enum."""
    PENDING = "pending"
    TRAINING = "training"
    ACTIVE = "active"
    INACTIVE = "inactive"
    FAILED = "failed"


class TradeExecutionMode(Enum):
    """Trade execution mode enum."""
    PAPER = "paper"
    LIVE = "live"
    SHADOW = "shadow"
