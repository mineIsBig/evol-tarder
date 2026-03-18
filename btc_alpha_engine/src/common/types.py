"""Common data types for BTC Alpha Engine."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Union

from pydantic import BaseModel, Field


class MarketData(BaseModel):
    """Base market data model."""
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    
    class Config:
        frozen = True


class FundingData(BaseModel):
    """CoinGlass funding rate data."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float
    
    class Config:
        frozen = True


class OIData(BaseModel):
    """CoinGlass open interest data."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float
    
    class Config:
        frozen = True


class LiquidationData(BaseModel):
    """CoinGlass liquidation data."""
    timestamp: datetime
    symbol: str
    side: str  # long/short
    quantity: float
    price: float
    
    class Config:
        frozen = True


class LongShortData(BaseModel):
    """CoinGlass long/short ratio data."""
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
    """CoinGlass taker buy/sell flow data."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float
    
    class Config:
        frozen = True


class Regime(str, Enum):
    """Market regime types."""
    TREND_UP = "trend_up"
    TREND_DOWN = "trend_down"
    MEAN_REVERT = "mean_revert"
    CROWDED_LONG = "crowded_long"
    CROWDED_SHORT = "crowded_short"
    PANIC_FLUSH = "panic_flush"
    SQUEEZE = "squeeze"
    
    def __str__(self) -> str:
        return self.value


class SignalSide(int, Enum):
    """Signal side types."""
    SHORT = -1
    NEUTRAL = 0
    LONG = 1


class OrderSide(str, Enum):
    """Order side types."""
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    """Order types."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class PositionSide(str, Enum):
    """Position side types."""
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class AccountState(BaseModel):
    """Account state snapshot."""
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    can_trade: bool = True
    breach_reason: Optional[str] = None


class DayStateData(BaseModel):
    """Daily trading state for risk management."""
    date: datetime  # Date at 00:00 UTC
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None


class Signal(BaseModel):
    """Trading signal."""
    timestamp: datetime
    symbol: str
    horizon_hours: int
    side: SignalSide
    probability: float
    confidence: float
    model_name: str
    metadata: Optional[Dict[str, Union[str, float, int]]] = None


class Order(BaseModel):
    """Order record."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: str = "pending"
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    commission: float = 0.0
    metadata: Optional[Dict[str, Union[str, float, int]]] = None


class Fill(BaseModel):
    """Fill/execution record."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    commission: float = 0.0
    fee_asset: str = "USD"


class Position(BaseModel):
    """Position record."""
    timestamp: datetime
    symbol: str
    side: PositionSide
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0