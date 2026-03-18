"""Common types and data structures for BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field


class Side(Enum):
    """Trade side enumeration."""
    BUY = 1
    SELL = -1
    FLAT = 0


class SignalType(Enum):
    """Signal type enumeration."""
    LONG = 1
    SHORT = -1
    NEUTRAL = 0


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


class PositionSide(Enum):
    """Position side enumeration."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class Regime(Enum):
    """Market regime enumeration."""
    TREND_UP = "trend_up"
    TREND_DOWN = "trend_down"
    MEAN_REVERT = "mean_revert"
    CROWDED_LONG = "crowded_long"
    CROWDED_SHORT = "crowded_short"
    PANIC_FLUSH = "panic_flush"
    SQUEEZE = "squeeze"
    UNKNOWN = "unknown"


class MarketData(BaseModel):
    """Market data structure."""
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: Optional[float] = None
    trades: Optional[int] = None
    
    class Config:
        frozen = True


class FundingData(BaseModel):
    """Funding rate data structure."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: Optional[float] = None
    index_price: Optional[float] = None
    open_interest: Optional[float] = None
    
    class Config:
        frozen = True


class OIData(BaseModel):
    """Open interest data structure."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: Optional[float] = None
    price: Optional[float] = None
    
    class Config:
        frozen = True


class LiquidationData(BaseModel):
    """Liquidation data structure."""
    timestamp: datetime
    symbol: str
    side: str  # long/short
    quantity: float
    price: float
    
    class Config:
        frozen = True


class LongShortData(BaseModel):
    """Long/short ratio data structure."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float
    
    class Config:
        frozen = True


class TakerFlowData(BaseModel):
    """Taker buy/sell flow data structure."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float
    buy_notional: Optional[float] = None
    sell_notional: Optional[float] = None
    
    class Config:
        frozen = True


class Signal(BaseModel):
    """Trading signal structure."""
    timestamp: datetime
    symbol: str
    horizon: int  # 1, 4, 8, 12, 24 hours
    side: int  # -1, 0, 1
    probability: float = Field(..., ge=0.0, le=1.0)
    confidence: float = Field(..., ge=0.0, le=1.0)
    model_name: str
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        frozen = True


class Order(BaseModel):
    """Order structure."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: str  # buy/sell
    order_type: str
    quantity: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None
    status: str = "pending"
    filled_quantity: Decimal = Decimal("0")
    avg_fill_price: Optional[Decimal] = None
    commission: Decimal = Decimal("0")
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        frozen = True


class Fill(BaseModel):
    """Fill/execution structure."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: str
    quantity: Decimal
    price: Decimal
    commission: Decimal = Decimal("0")
    fee_asset: str = "USD"
    
    class Config:
        frozen = True


class Position(BaseModel):
    """Position structure."""
    timestamp: datetime
    symbol: str
    side: str  # long/short/flat
    quantity: Decimal
    entry_price: Optional[Decimal] = None
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    margin_used: Decimal = Decimal("0")
    leverage: Decimal = Decimal("1")
    
    class Config:
        frozen = True


class AccountState(BaseModel):
    """Account state structure."""
    timestamp: datetime
    equity: Decimal
    cash: Decimal
    margin_used: Decimal
    margin_available: Decimal
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    can_trade: bool = True
    breach_reason: Optional[str] = None
    
    class Config:
        frozen = True


class DayState(BaseModel):
    """Daily trading state for risk management."""
    date: datetime
    opening_equity: Decimal
    eod_high_water_mark: Decimal
    daily_loss_floor: Decimal
    eod_trailing_floor: Decimal
    can_trade: bool = True
    breach_reason: Optional[str] = None
    
    class Config:
        frozen = True


class ModelPrediction(BaseModel):
    """Model prediction structure."""
    timestamp: datetime
    model_name: str
    horizon: int
    prediction: float  # -1 to 1
    probability: float
    confidence: float
    features_used: List[str]
    
    class Config:
        frozen = True


class WalkForwardFold(BaseModel):
    """Walk-forward validation fold structure."""
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    purge_start: Optional[datetime] = None
    purge_end: Optional[datetime] = None
    embargo_end: Optional[datetime] = None
    
    class Config:
        frozen = True


class RiskCheckResult(BaseModel):
    """Risk check result structure."""
    passed: bool
    check_type: str
    message: str
    severity: str  # info, warning, critical
    timestamp: datetime
    
    class Config:
        frozen = True


class FeatureVector(BaseModel):
    """Feature vector structure."""
    timestamp: datetime
    symbol: str
    features: Dict[str, float]
    feature_names: List[str]
    
    class Config:
        frozen = True


class Label(BaseModel):
    """Label structure for training."""
    timestamp: datetime
    symbol: str
    horizon: int
    forward_return: float
    ternary_label: int  # -1, 0, 1
    mfe: Optional[float] = None
    mae: Optional[float] = None
    
    class Config:
        frozen = True