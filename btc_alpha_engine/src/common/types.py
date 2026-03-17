from enum import Enum
from typing import Dict, List, Optional, Union
from datetime import datetime
from dataclasses import dataclass
import numpy as np
import pandas as pd

# Core types
Symbol = str
Horizon = int  # hours
Timestamp = datetime


class TradeSide(Enum):
    LONG = 1
    SHORT = -1
    NEUTRAL = 0


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderStatus(Enum):
    NEW = "new"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class RiskBreachReason(Enum):
    DAILY_LOSS = "daily_loss_breach"
    EOD_TRAILING = "eod_trailing_breach"
    POSITION_LIMIT = "position_limit_breach"
    LEVERAGE_LIMIT = "leverage_limit_breach"


@dataclass
class Signal:
    timestamp: Timestamp
    symbol: Symbol
    horizon: Horizon
    side: TradeSide
    confidence: float  # 0.0 to 1.0
    strength: float  # Model prediction strength
    model_id: str
    features_used: List[str]


@dataclass
class Position:
    symbol: Symbol
    side: TradeSide
    quantity: float
    entry_price: float
    current_price: float
    pnl: float
    timestamp: Timestamp


@dataclass
class AccountState:
    timestamp: Timestamp
    equity: float
    cash: float
    positions_value: float
    total_pnl: float
    daily_opening_equity: float
    eod_high_water_mark: float
    can_trade: bool
    risk_breach_reason: Optional[RiskBreachReason] = None


@dataclass
class Order:
    order_id: str
    symbol: Symbol
    side: TradeSide
    quantity: float
    order_type: OrderType
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: OrderStatus = OrderStatus.NEW
    timestamp: Timestamp = None
    filled_quantity: float = 0.0
    avg_fill_price: float = 0.0


@dataclass
class Fill:
    fill_id: str
    order_id: str
    symbol: Symbol
    side: TradeSide
    quantity: float
    price: float
    timestamp: Timestamp
    fee: float = 0.0


@dataclass
class MarketData:
    timestamp: Timestamp
    symbol: Symbol
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class FeatureSet:
    timestamp: Timestamp
    symbol: Symbol
    features: Dict[str, float]
    labels: Dict[str, Union[float, int]]


@dataclass
class ModelPrediction:
    model_id: str
    timestamp: Timestamp
    symbol: Symbol
    horizon: Horizon
    prediction: float  # Raw model output
    probability: float  # Calibrated probability
    confidence: float  # Prediction confidence


@dataclass
class RiskMetrics:
    timestamp: Timestamp
    volatility: float
    value_at_risk: float
    max_drawdown: float
    sharpe_ratio: float
