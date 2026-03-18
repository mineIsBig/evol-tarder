"""Common data types for BTC Alpha Engine."""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel


class MarketData(BaseModel):
    """Base market data model."""
    timestamp: datetime
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: Optional[float] = None
    trades: Optional[int] = None


class FundingData(BaseModel):
    """CoinGlass funding rate data."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float


class OIData(BaseModel):
    """CoinGlass open interest data."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float


class LiquidationData(BaseModel):
    """CoinGlass liquidation data."""
    timestamp: datetime
    symbol: str
    side: str  # long/short
    quantity: float
    price: float


class LongShortData(BaseModel):
    """CoinGlass long/short ratio data."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float


class TakerFlowData(BaseModel):
    """CoinGlass taker buy/sell flow data."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float


class Signal(BaseModel):
    """Trading signal."""
    timestamp: datetime
    symbol: str
    horizon: int  # hours
    side: int  # -1, 0, 1
    probability: float
    confidence: float
    model_name: str
    metadata: Optional[Dict[str, Any]] = None


class Position(BaseModel):
    """Position information."""
    timestamp: datetime
    symbol: str
    side: str  # long, short, flat
    quantity: float
    entry_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    leverage: float = 1.0


class Order(BaseModel):
    """Order information."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: str  # buy, sell
    order_type: str  # market, limit, etc.
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: str = "pending"  # pending, open, filled, etc.
    filled_quantity: float = 0.0
    avg_fill_price: Optional[float] = None
    commission: float = 0.0
    metadata: Optional[Dict[str, Any]] = None


class Fill(BaseModel):
    """Fill/execution information."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: str  # buy, sell
    quantity: float
    price: float
    commission: float = 0.0
    fee_asset: str = "USD"


class AccountState(BaseModel):
    """Account state information."""
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    can_trade: bool = True
    breach_reason: Optional[str] = None


class DayState(BaseModel):
    """Daily trading state for risk management."""
    date: datetime  # Date at 00:00 UTC
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None
