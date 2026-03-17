"""Core types and enums for BTC Alpha Engine."""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any, TypedDict
from dataclasses import dataclass, field
import numpy as np


class Side(Enum):
    """Trade side enumeration."""
    BUY = 1
    SELL = -1
    NEUTRAL = 0


class Horizon(Enum):
    """Prediction horizon enumeration."""
    H1 = "1h"
    H4 = "4h"
    H8 = "8h"
    H12 = "12h"
    H24 = "24h"


@dataclass
class Signal:
    """Trading signal with metadata."""
    timestamp: datetime
    symbol: str
    side: Side
    confidence: float
    horizon: Horizon
    model_name: str
    model_version: str
    features: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not 0 <= self.confidence <= 1:
            raise ValueError(f"Confidence must be in [0, 1], got {self.confidence}")


@dataclass
class Position:
    """Position state."""
    symbol: str
    side: Side
    size: Decimal
    entry_price: Decimal
    entry_time: datetime
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    margin_used: Decimal = Decimal("0")
    leverage: float = 1.0
    
    @property
    def is_long(self) -> bool:
        return self.side == Side.BUY
    
    @property
    def is_short(self) -> bool:
        return self.side == Side.SELL
    
    @property
    def is_flat(self) -> bool:
        return self.size == 0 or self.side == Side.NEUTRAL


@dataclass
class Order:
    """Order representation."""
    id: str
    symbol: str
    side: Side
    order_type: str  # market, limit, stop
    size: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    status: str = "pending"  # pending, open, filled, cancelled, rejected
    filled_size: Decimal = Decimal("0")
    remaining_size: Decimal = Decimal("0")
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Fill:
    """Fill/execution record."""
    id: str
    order_id: str
    symbol: str
    side: Side
    size: Decimal
    price: Decimal
    timestamp: datetime
    fee: Decimal = Decimal("0")
    fee_asset: str = "USDC"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AccountState:
    """Account state snapshot."""
    timestamp: datetime
    equity: Decimal
    cash: Decimal
    buying_power: Decimal
    margin_used: Decimal
    unrealized_pnl: Decimal
    realized_pnl_today: Decimal
    open_positions: List[Position] = field(default_factory=list)
    
    # Risk state
    daily_opening_equity: Decimal = Decimal("0")
    eod_high_water_mark: Decimal = Decimal("0")
    can_trade: bool = True
    breach_reason: Optional[str] = None
    
    @property
    def total_pnl(self) -> Decimal:
        return self.unrealized_pnl + self.realized_pnl_today


@dataclass
class ModelPrediction:
    """Model prediction output."""
    timestamp: datetime
    symbol: str
    horizon: Horizon
    model_name: str
    model_version: str
    probability_up: float
    probability_down: float
    probability_neutral: float
    expected_return: float
    confidence: float
    features_used: List[str] = field(default_factory=list)
    
    @property
    def predicted_side(self) -> Side:
        probs = {
            Side.BUY: self.probability_up,
            Side.SELL: self.probability_down,
            Side.NEUTRAL: self.probability_neutral,
        }
        return max(probs, key=probs.get)


class FeatureVector(TypedDict, total=False):
    """Feature vector type."""
    # Price features
    returns_1h: float
    returns_4h: float
    returns_8h: float
    returns_12h: float
    returns_24h: float
    volatility_24h: float
    
    # Funding features
    funding_rate: float
    funding_change_1h: float
    funding_zscore_24h: float
    funding_extreme_flag: int
    
    # OI features
    oi_level: float
    oi_change_1h: float
    oi_acceleration: float
    oi_price_divergence: float
    
    # Liquidation features
    liq_imbalance: float
    liq_shock_flag: int
    liq_cascade_score: float
    
    # Flow features
    taker_buy_ratio: float
    taker_sell_ratio: float
    taker_flow_divergence: float
    
    # Long/Short features
    long_short_ratio: float
    long_short_change_1h: float
    top_trader_long_ratio: float
    
    # Interaction features
    funding_x_oi: float
    liq_x_taker_flow: float
    
    # Regime features
    regime_trend_up: int
    regime_trend_down: int
    regime_mean_revert: int
    regime_crowded_long: int
    regime_crowded_short: int
    regime_panic_flush: int
    regime_squeeze: int


# Type aliases
FeatureMatrix = np.ndarray
LabelVector = np.ndarray
ModelConfig = Dict[str, Any]
