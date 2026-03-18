"""Common types and data structures for BTC Alpha Engine."""
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd


class Side(Enum):
    """Trade side enumeration."""
    BUY = 1
    SELL = -1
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


@dataclass
class MarketData:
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
    funding_rate: Optional[float] = None
    open_interest: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "symbol": self.symbol,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "quote_volume": self.quote_volume,
            "trades": self.trades,
            "funding_rate": self.funding_rate,
            "open_interest": self.open_interest,
        }


@dataclass
class Signal:
    """Trading signal structure."""
    timestamp: datetime
    symbol: str
    horizon: int  # 1, 4, 8, 12, 24 hours
    side: Side
    probability: float
    confidence: float
    model_name: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not -1 <= self.probability <= 1:
            raise ValueError(f"Probability must be in [-1, 1], got {self.probability}")
        if not 0 <= self.confidence <= 1:
            raise ValueError(f"Confidence must be in [0, 1], got {self.confidence}")


@dataclass
class Position:
    """Position structure."""
    timestamp: datetime
    symbol: str
    side: PositionSide
    quantity: float
    entry_price: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0
    
    @property
    def notional(self) -> float:
        return self.quantity * self.entry_price
    
    @property
    def is_long(self) -> bool:
        return self.side == PositionSide.LONG
    
    @property
    def is_short(self) -> bool:
        return self.side == PositionSide.SHORT
    
    @property
    def is_flat(self) -> bool:
        return self.side == PositionSide.FLAT or self.quantity == 0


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
class RiskState:
    """Risk state structure."""
    date: datetime
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None
    
    def check_daily_loss(self, current_equity: float) -> bool:
        """Check if daily loss limit is breached."""
        return current_equity < self.daily_loss_floor
    
    def check_eod_trailing(self, current_equity: float) -> bool:
        """Check if EOD trailing loss limit is breached."""
        return current_equity < self.eod_trailing_floor


@dataclass
class ModelPrediction:
    """Model prediction structure."""
    timestamp: datetime
    model_name: str
    horizon: int
    prediction: float  # -1 to 1
    probability: float  # 0 to 1
    confidence: float  # 0 to 1
    features_used: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not -1 <= self.prediction <= 1:
            raise ValueError(f"Prediction must be in [-1, 1], got {self.prediction}")


@dataclass
class FeatureVector:
    """Feature vector structure."""
    timestamp: datetime
    symbol: str
    features: Dict[str, float]
    
    def to_array(self, feature_names: List[str]) -> np.ndarray:
        return np.array([self.features.get(f, 0.0) for f in feature_names])
    
    def to_series(self) -> pd.Series:
        return pd.Series(self.features)


@dataclass
class LabelData:
    """Label data structure for training."""
    timestamp: datetime
    symbol: str
    horizon: int
    forward_return: float
    ternary_label: int  # -1, 0, 1
    mfe: Optional[float] = None  # Maximum favorable excursion
    mae: Optional[float] = None  # Maximum adverse excursion
    
    def __post_init__(self):
        if self.ternary_label not in (-1, 0, 1):
            raise ValueError(f"Ternary label must be -1, 0, or 1, got {self.ternary_label}")


@dataclass
class WalkForwardFold:
    """Walk-forward validation fold."""
    fold_number: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    purge_start: Optional[datetime] = None
    purge_end: Optional[datetime] = None


@dataclass
class ModelMetrics:
    """Model performance metrics."""
    model_name: str
    horizon: int
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    calmar_ratio: float
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    auc_roc: float
    training_samples: int
    test_samples: int
    breach_count: int = 0
