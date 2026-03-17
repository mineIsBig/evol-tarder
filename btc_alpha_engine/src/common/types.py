"""Common types and enums for BTC Alpha Engine."""

from datetime import datetime
from decimal import Decimal
from enum import Enum, IntEnum
from typing import Any, Dict, List, Optional, TypedDict

import pandas as pd
from pydantic import BaseModel, Field


# =============================================================================
# Enums
# =============================================================================

class TradingMode(str, Enum):
    """Trading mode enumeration."""
    LIVE = "live"
    PAPER = "paper"
    SHADOW = "shadow"
    BACKTEST = "backtest"


class OrderSide(str, Enum):
    """Order side enumeration."""
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    """Order type enumeration."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    TRAILING_STOP = "trailing_stop"


class OrderStatus(str, Enum):
    """Order status enumeration."""
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class TimeInForce(str, Enum):
    """Time in force enumeration."""
    GTC = "gtc"  # Good till cancelled
    IOC = "ioc"  # Immediate or cancel
    FOK = "fok"  # Fill or kill
    GTD = "gtd"  # Good till date


class PositionSide(str, Enum):
    """Position side enumeration."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class SignalDirection(IntEnum):
    """Signal direction enumeration."""
    SHORT = -1
    NEUTRAL = 0
    LONG = 1


class ModelType(str, Enum):
    """Model type enumeration."""
    LOGISTIC_REGRESSION = "logistic_regression"
    ELASTIC_NET = "elastic_net"
    RANDOM_FOREST = "random_forest"
    GRADIENT_BOOSTING = "gradient_boosting"
    LIGHTGBM = "lightgbm"
    XGBOOST = "xgboost"
    SEQUENCE_MODEL = "sequence_model"


class RegimeType(str, Enum):
    """Market regime type enumeration."""
    TREND_UP = "trend_up"
    TREND_DOWN = "trend_down"
    MEAN_REVERT = "mean_revert"
    CROWDED_LONG = "crowded_long"
    CROWDED_SHORT = "crowded_short"
    PANIC_FLUSH = "panic_flush"
    SQUEEZE = "squeeze"
    UNKNOWN = "unknown"


class RiskBreachType(str, Enum):
    """Risk breach type enumeration."""
    DAILY_LOSS_LIMIT = "daily_loss_limit"
    EOD_TRAILING_LOSS_LIMIT = "eod_trailing_loss_limit"
    MAX_DRAWDOWN = "max_drawdown"
    POSITION_SIZE_LIMIT = "position_size_limit"
    LEVERAGE_LIMIT = "leverage_limit"
    MANUAL_KILL_SWITCH = "manual_kill_switch"


# =============================================================================
# Pydantic Models
# =============================================================================

class PriceBar(BaseModel):
    """Price bar (OHLCV) data."""
    timestamp: datetime
    symbol: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    
    class Config:
        json_encoders = {
            Decimal: str,
            datetime: lambda v: v.isoformat(),
        }


class FundingData(BaseModel):
    """Funding rate data."""
    timestamp: datetime
    symbol: str
    funding_rate: Decimal
    predicted_rate: Optional[Decimal] = None
    
    class Config:
        json_encoders = {Decimal: str}


class OpenInterestData(BaseModel):
    """Open interest data."""
    timestamp: datetime
    symbol: str
    open_interest: Decimal
    open_interest_usd: Optional[Decimal] = None
    
    class Config:
        json_encoders = {Decimal: str}


class LiquidationData(BaseModel):
    """Liquidation data."""
    timestamp: datetime
    symbol: str
    long_liquidations: Decimal
    short_liquidations: Decimal
    total_liquidations: Decimal
    
    class Config:
        json_encoders = {Decimal: str}


class LongShortRatioData(BaseModel):
    """Long/short ratio data."""
    timestamp: datetime
    symbol: str
    long_ratio: Decimal
    short_ratio: Decimal
    long_account_ratio: Optional[Decimal] = None
    short_account_ratio: Optional[Decimal] = None
    
    class Config:
        json_encoders = {Decimal: str}


class TakerFlowData(BaseModel):
    """Taker buy/sell flow data."""
    timestamp: datetime
    symbol: str
    buy_volume: Decimal
    sell_volume: Decimal
    buy_sell_ratio: Decimal
    
    class Config:
        json_encoders = {Decimal: str}


class Signal(BaseModel):
    """Trading signal."""
    timestamp: datetime
    symbol: str
    horizon_hours: int
    direction: SignalDirection
    confidence: float = Field(ge=0.0, le=1.0)
    probability: float = Field(ge=0.0, le=1.0)
    model_id: str
    features: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


class Order(BaseModel):
    """Order data."""
    id: str
    timestamp: datetime
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None
    time_in_force: TimeInForce = TimeInForce.GTC
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: Decimal = Field(default=Decimal("0"))
    avg_fill_price: Optional[Decimal] = None
    
    class Config:
        json_encoders = {Decimal: str}


class Fill(BaseModel):
    """Fill data."""
    id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: OrderSide
    quantity: Decimal
    price: Decimal
    fee: Decimal
    
    class Config:
        json_encoders = {Decimal: str}


class Position(BaseModel):
    """Position data."""
    symbol: str
    side: PositionSide
    quantity: Decimal
    entry_price: Decimal
    current_price: Decimal
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    margin_used: Decimal
    leverage: Decimal
    
    class Config:
        json_encoders = {Decimal: str}


class AccountSnapshot(BaseModel):
    """Account snapshot."""
    timestamp: datetime
    equity: Decimal
    cash: Decimal
    margin_used: Decimal
    margin_available: Decimal
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    positions: List[Position]
    
    class Config:
        json_encoders = {Decimal: str}


class DayState(BaseModel):
    """Day state for risk management."""
    date: datetime
    opening_equity: Decimal
    eod_high_water_mark: Decimal
    daily_loss_floor: Decimal
    eod_trailing_floor: Decimal
    can_trade: bool
    breach_reason: Optional[RiskBreachType] = None
    
    class Config:
        json_encoders = {Decimal: str}


# =============================================================================
# TypedDicts
# =============================================================================

class FeatureVector(TypedDict):
    """Feature vector type."""
    timestamp: datetime
    symbol: str
    features: Dict[str, float]


class LabelData(TypedDict):
    """Label data type."""
    timestamp: datetime
    symbol: str
    horizon_hours: int
    forward_return: float
    side_label: int
    mfe: float
    mae: float


# =============================================================================
# Type Aliases
# =============================================================================

DataFrame = pd.DataFrame
Series = pd.Series
Timestamp = pd.Timestamp