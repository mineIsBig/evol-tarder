"""Hyperliquid API client for market data and trading."""
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import httpx
from pydantic import BaseModel

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData, Order, OrderType, Side, OrderStatus


logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with paper trading support."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.live_trading_enabled = self.settings.live_trading_enabled
        
        # Use testnet by default, mainnet only if live trading enabled
        if self.live_trading_enabled:
            self.base_url = self.config["mainnet_url"]
            logger.warning("LIVE TRADING ENABLED - Using Hyperliquid mainnet")
        else:
            self.base_url = self.config["testnet_url"]
            logger.info("Live trading disabled - Using Hyperliquid testnet/paper mode")
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={
                "User-Agent": "BTC-Alpha-Engine/1.0",
                "Content-Type": "application/json",
            }
        )
        
        # Authentication (only for live trading)
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        
        if self.live_trading_enabled and not (self.private_key and self.public_key):
            raise ValueError("Live trading enabled but API keys not configured")
    
    async def _rate_limit(self) -> None:
        """Apply rate limiting."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 60.0 / 120  # 120 requests per minute
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            await asyncio.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def _make_request(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make API request with retry logic."""
        await self._rate_limit()
        
        for attempt in range(self.retry_attempts):
            try:
                response = await self.client.post(endpoint, json=payload)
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
    
    async def get_candle_snapshot(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[MarketData]:
        """Get candlestick data."""
        payload = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time,
                "endTime": end_time,
            }
        }
        
        response = await self._make_request("/info", payload)
        data = response.get("data", [])
        
        result = []
        for item in data:
            try:
                market_data = MarketData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=coin,
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"]),
                )
                result.append(market_data)
            except (KeyError, ValueError, TypeError) as e:
                logger.warning(f"Skipping invalid candle data: {item}, error: {e}")
        
        return result
    
    async def get_all_mids(self) -> Dict[str, float]:
        """Get all mid prices."""
        payload = {"type": "allMids"}
        response = await self._make_request("/info", payload)
        return response.get("data", {})
    
    async def get_user_fills(self, address: Optional[str] = None) -> List[Dict]:
        """Get user fills. Requires authentication."""
        if not self.live_trading_enabled:
            logger.debug("Paper mode - returning empty fills")
            return []
        
        addr = address or self.public_key
        if not addr:
            raise ValueError("Address required for user fills")
        
        payload = {
            "type": "userFills",
            "user": addr,
        }
        
        response = await self._make_request("/info", payload)
        return response.get("data", [])
    
    async def place_order(
        self,
        coin: str,
        side: Side,
        size: float,
        price: Optional[float] = None,
        order_type: OrderType = OrderType.MARKET,
        reduce_only: bool = False,
    ) -> Dict[str, Any]:
        """Place an order. Only works in live trading mode."""
        if not self.live_trading_enabled:
            logger.warning("Order placement blocked - live trading disabled")
            return {
                "status": "blocked",
                "reason": "live_trading_disabled",
                "message": "Order would have been placed in live mode",
                "coin": coin,
                "side": side.value,
                "size": size,
                "price": price,
                "order_type": order_type.value,
            }
        
        # TODO: Implement actual order signing and submission
        # This requires ETH wallet integration for Hyperliquid
        logger.error("Live order submission not yet implemented - requires wallet integration")
        raise NotImplementedError("Live order submission requires ETH wallet integration")
    
    async def cancel_order(self, coin: str, oid: int) -> Dict[str, Any]:
        """Cancel an order. Only works in live trading mode."""
        if not self.live_trading_enabled:
            logger.warning("Order cancellation blocked - live trading disabled")
            return {
                "status": "blocked",
                "reason": "live_trading_disabled",
                "message": "Order would have been cancelled in live mode",
            }
        
        raise NotImplementedError("Live order cancellation requires wallet integration")
    
    async def cancel_all_orders(self, coin: Optional[str] = None) -> Dict[str, Any]:
        """Cancel all orders. Only works in live trading mode."""
        if not self.live_trading_enabled:
            logger.warning("Cancel all blocked - live trading disabled")
            return {
                "status": "blocked",
                "reason": "live_trading_disabled",
                "message": "All orders would have been cancelled in live mode",
            }
        
        raise NotImplementedError("Live order cancellation requires wallet integration")
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()