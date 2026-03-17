"""Core type definitions for the trading system."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


class Side(Enum):
    """Trade side."""
    BUY = 1
    SELL = -1
    HOLD = 0


class OrderType(Enum):
    """Order type."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderStatus(Enum):
    """Order status."""
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class SignalType(Enum):
    """Signal type."""
    LONG = 1
    SHORT = -1
    NEUTRAL = 0


@dataclass
class Signal:
    """Trading signal."""
    timestamp: datetime
    symbol: str
    horizon: int  # hours
    side: Side
    confidence: float  # 0-1
    probability: float  # 0-1
    model_id: str
    features: Dict[str, float]
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Position:
    """Position state."""
    symbol: str
    side: Side
    size: Decimal
    entry_price: Decimal
    entry_time: datetime
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    leverage: float
    margin: Decimal
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None


@dataclass
class Order:
    """Order state."""
    order_id: str
    symbol: str
    side: Side
    order_type: OrderType
    size: Decimal
    price: Optional[Decimal]
    stop_price: Optional[Decimal]
    status: OrderStatus
    created_at: datetime
    updated_at: datetime
    filled_size: Decimal = Decimal("0")
    avg_fill_price: Optional[Decimal] = None
    client_order_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Fill:
    """Fill record."""
    fill_id: str
    order_id: str
    symbol: str
    side: Side
    size: Decimal
    price: Decimal
    fee: Decimal
    fee_asset: str
    timestamp: datetime
    is_maker: bool = False


@dataclass
class AccountSnapshot:
    """Account state snapshot."""
    timestamp: datetime
    equity: Decimal
    available_margin: Decimal
    used_margin: Decimal
    unrealized_pnl: Decimal
    realized_pnl_today: Decimal
    open_positions: List[Position]
    open_orders: List[Order]
    day_opening_equity: Decimal
    eod_high_water_mark: Decimal
    can_trade: bool
    breach_reason: Optional[str] = None


@dataclass
class ModelPrediction:
    """Model prediction output."""
    model_id: str
    horizon: int
    timestamp: datetime
    probability_up: float
    probability_down: float
    confidence: float
    features_used: List[str]
    raw_score: float
    calibrated: bool = False


@dataclass
class FeatureVector:
    """Feature vector for model input."""
    timestamp: datetime
    symbol: str
    features: Dict[str, float]
    feature_names: List[str]
    
    def to_array(self) -> np.ndarray:
        """Convert to numpy array."""
        return np.array([self.features.get(f, 0.0) for f in self.feature_names])
    
    def to_series(self) -> pd.Series:
        """Convert to pandas Series."""
        return pd.Series(self.features)


@dataclass
class LabelVector:
    """Label vector for model training."""
    timestamp: datetime
    symbol: str
    horizon: int
    forward_return: float
    side_label: int  # -1, 0, 1
    mfe: float  # Maximum Favorable Excursion
    mae: float  # Maximum Adverse Excursion
    touched_barrier: bool


@dataclass
class Bar:
    """OHLCV bar."""
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: float
    trades: int = 0


@dataclass
class RiskState:
    """Risk management state."""
    timestamp: datetime
    day_opening_equity: Decimal
    daily_loss_limit: Decimal
    eod_high_water_mark: Decimal
    eod_trailing_floor: Decimal
    current_equity: Decimal
    can_trade: bool
    breach_reason: Optional[str] = None
    last_reset_utc: Optional[datetime] = None


Horizons = [1, 4, 8, 12, 24]
