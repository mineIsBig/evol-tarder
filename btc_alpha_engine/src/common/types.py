"""Core data types for BTC Alpha Engine."""

from enum import Enum
from typing import Dict, List, Optional, NamedTuple
from datetime import datetime
from dataclasses import dataclass
import numpy as np


class Side(Enum):
    """Order/position side."""
    LONG = 1
    SHORT = -1
    NEUTRAL = 0


class Signal(NamedTuple):
    """Trading signal with confidence."""
    side: Side
    confidence: float  # 0.0 to 1.0
    timestamp: datetime
    horizon: int  # hours


class OrderType(Enum):
    """Order types."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"


class OrderStatus(Enum):
    """Order status."""
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class Position:
    """Current position state."""
    symbol: str
    side: Side
    size: float
    entry_price: float
    timestamp: datetime
    unrealized_pnl: float = 0.0


@dataclass
class Fill:
    """Order fill details."""
    order_id: str
    symbol: str
    side: Side
    size: float
    price: float
    timestamp: datetime
    fee: float = 0.0


@dataclass
class Bar:
    """Price bar data."""
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class FeatureVector:
    """Feature vector for model input."""
    timestamp: datetime
    features: Dict[str, float]
    symbol: str


@dataclass
class ModelPrediction:
    """Model prediction output."""
    model_id: str
    timestamp: datetime
    symbol: str
    horizon: int
    prediction: float  # probability of positive return
    confidence: float  # model confidence


@dataclass
class RiskState:
    """Current risk state."""
    equity: float
    available_capital: float
    total_exposure: float
    daily_pnl: float
    daily_high_water_mark: float
    can_trade: bool
    last_breach_reason: Optional[str] = None
    timestamp: datetime = None
