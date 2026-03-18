"""Common types and data structures for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any

import numpy as np
import pandas as pd


class SignalSide(Enum):
    """Trading signal sides."""
    SHORT = -1
    NEUTRAL = 0
    LONG = 1


class OrderSide(Enum):
    """Order sides."""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """Order types."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderStatus(Enum):
    """Order statuses."""
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class PositionSide(Enum):
    """Position sides."""
    FLAT = "flat"
    LONG = "long"
    SHORT = "short"


class Regime(Enum):
    """Market regimes."""
    TREND_UP = "trend_up"
    TREND_DOWN = "trend_down"
    MEAN_REVERT = "mean_revert"
    CROWDED_LONG = "crowded_long"
    CROWDED_SHORT = "crowded_short"
    PANIC_FLUSH = "panic_flush"
    SQUEEZE = "squeeze"
    UNKNOWN = "unknown"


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
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "symbol": self.symbol,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
        }


@dataclass
class FundingData:
    """Funding rate data structure."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float


@dataclass
class OpenInterestData:
    """Open interest data structure."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float


@dataclass
class LiquidationData:
    """Liquidation data structure."""
    timestamp: datetime
    symbol: str
    side: str
    quantity: float
    price: float


@dataclass
class LongShortRatioData:
    """Long/short ratio data structure."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float


@dataclass
class TakerFlowData:
    """Taker buy/sell flow data structure."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float


@dataclass
class Signal:
    """Trading signal structure."""
    timestamp: datetime
    symbol: str
    horizon: int  # 1, 4, 8, 12, 24 hours
    side: SignalSide
    probability: float  # 0 to 1
    confidence: float  # 0 to 1
    model_name: str
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Order:
    """Order structure."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    commission: float = 0.0
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class Fill:
    """Fill/execution structure."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    commission: float = 0.0
    fee_asset: str = "USD"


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


@dataclass
class AccountSnapshot:
    """Account equity snapshot."""
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    can_trade: bool = True
    breach_reason: Optional[str] = None


@dataclass
class DayState:
    """Daily trading state for risk management."""
    date: datetime
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None


@dataclass
class ModelMetrics:
    """Model performance metrics."""
    model_name: str
    horizon: int
    timestamp: datetime
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    calmar_ratio: float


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


# Type aliases
FeatureVector = Dict[str, float]
FeatureMatrix = pd.DataFrame
LabelVector = np.ndarray
ModelPredictions = np.ndarray


if __name__ == "__main__":
    # Test types
    signal = Signal(
        timestamp=datetime.utcnow(),
        symbol="BTC",
        horizon=1,
        side=SignalSide.LONG,
        probability=0.75,
        confidence=0.8,
        model_name="test_model"
    )
    print(f"Signal: {signal}")
    
    order = Order(
        order_id="12345",
        timestamp=datetime.utcnow(),
        symbol="BTC",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        quantity=0.1
    )
    print(f"Order: {order}")