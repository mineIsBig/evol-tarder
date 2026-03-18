"""Hyperliquid API client for price data and trading."""
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
import httpx
from pydantic import BaseModel, Field

from src.common.config import get_settings, load_yaml_config
from src.common.logging import get_logger
from src.common.types import MarketData, Side, Order, OrderType, OrderStatus


logger = get_logger(__name__)


class HyperliquidCandle(BaseModel):
    """Hyperliquid candle data."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class HyperliquidClient:
    """Hyperliquid API client with paper trading fallback."""
    
    def __init__(self, use_testnet: bool = True):
        self.settings = get_settings()
        self.config = load_yaml_config("data_sources")["hyperliquid"]
        self.use_testnet = use_testnet
        self.base_url = (
            self.config["testnet_url"] if use_testnet 
            else self.config["mainnet_url"]
        )
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Live trading disabled by default
        self.live_trading_enabled = self.settings.live_trading_enabled and not self.settings.paper_mode
        
        # Check if we have credentials
        self.has_credentials = (
            self.settings.hyperliquid_private_key is not None and 
            self.settings.hyperliquid_public_key is not None
        )
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
        )
        
        logger.info(
            f"Hyperliquid client initialized: testnet={use_testnet}, "
            f"live_trading={self.live_trading_enabled}, has_credentials={self.has_credentials}"
        )
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def _rate_limit(self) -> None:
        """Apply rate limiting."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 60.0 / 100  # 100 requests per minute
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            await asyncio.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def _make_request(
        self, 
        endpoint: str, 
        params: Optional[Dict[str, Any]] = None,
        method: str = "GET"
    ) -> Dict[str, Any]:
        """Make API request with retry logic."""
        await self._rate_limit()
        
        for attempt in range(self.retry_attempts):
            try:
                if method.upper() == "GET":
                    response = await self.client.get(endpoint, params=params)
                else:
                    response = await self.client.post(endpoint, json=params)
                
                response.raise_for_status()
                return response.json()
            
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
            
            except Exception as e:
                logger.error(f"Error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
    
    async def get_candles(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: int = 1000
    ) -> List[HyperliquidCandle]:
        """Get candle data from Hyperliquid."""
        params = {
            "coin": coin,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = start_time
        if end_time:
            params["endTime"] = end_time
        
        response = await self._make_request("/info/candles", params)
        
        candles = []
        for item in response:
            try:
                candle = HyperliquidCandle(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"]),
                )
                candles.append(candle)
            except (KeyError, ValueError, TypeError) as e:
                logger.warning(f"Skipping invalid candle data: {item}, error: {e}")
        
        return candles
    
    async def get_orderbook(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get orderbook snapshot."""
        params = {"coin": coin}
        return await self._make_request("/info/orderbook", params)
    
    async def get_mark_price(self, coin: str = "BTC") -> float:
        """Get current mark price."""
        params = {"coin": coin}
        response = await self._make_request("/info/markPrice", params)
        return float(response.get("markPrice", 0))
    
    # Trading methods - all protected by feature flag
    async def place_order(
        self,
        coin: str,
        side: Side,
        quantity: float,
        order_type: OrderType = OrderType.MARKET,
        price: Optional[float] = None,
        stop_price: Optional[float] = None
    ) -> Optional[Order]:
        """Place an order - returns None if live trading is disabled."""
        if not self.live_trading_enabled:
            logger.warning("Live trading is disabled. Use paper broker instead.")
            return None
        
        if not self.has_credentials:
            logger.error("Cannot place order: no credentials configured")
            return None
        
        # TODO: Implement actual order placement with signature
        logger.info(f"Would place {order_type.value} order: {side.name} {quantity} {coin}")
        
        return Order(
            order_id=f"mock-{int(time.time() * 1000)}",
            timestamp=datetime.utcnow(),
            symbol=coin,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            status=OrderStatus.PENDING,
        )
    
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an order."""
        if not self.live_trading_enabled:
            logger.warning("Live trading is disabled.")
            return False
        
        # TODO: Implement actual cancel with signature
        logger.info(f"Would cancel order: {order_id}")
        return True
    
    async def cancel_all_orders(self, coin: str = "BTC") -> bool:
        """Cancel all orders for a coin."""
        if not self.live_trading_enabled:
            logger.warning("Live trading is disabled.")
            return False
        
        # TODO: Implement actual cancel all with signature
        logger.info(f"Would cancel all orders for {coin}")
        return True
    
    async def get_positions(self, coin: str = "BTC") -> List[Dict[str, Any]]:
        """Get current positions."""
        if not self.live_trading_enabled:
            return []
        
        # TODO: Implement actual position query with signature
        return []
