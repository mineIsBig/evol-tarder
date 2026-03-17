# src/data/hyperliquid_client.py
"""Hyperliquid API client for price data and trading."""
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData

logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client for market data and trading."""
    
    def __init__(self, use_testnet: bool = True):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.use_testnet = use_testnet
        self.base_url = (
            self.config["testnet_url"] if use_testnet 
            else self.config["mainnet_url"]
        )
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.endpoints = self.config.get("endpoints", {})
        self.last_request_time = 0
        
        # Trading is disabled by default
        self.trading_enabled = self.settings.live_trading_enabled
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        
        self.client = httpx.AsyncClient(
            headers={
                "User-Agent": "BTC-Alpha-Engine/0.1.0",
                "Content-Type": "application/json"
            },
            timeout=self.timeout
        )
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    def _wait_for_rate_limit(self):
        """Wait if necessary to respect rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 10 requests per second max
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                response = await self.client.post(url, json=params)
                response.raise_for_status()
                return response.json()
            
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error: {e.response.status_code} - {e.response.text}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
            
            except (httpx.RequestError, httpx.TimeoutException) as e:
                logger.error(f"Request error: {str(e)}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
    
    async def get_candle_snapshot(self, coin: str = "BTC", interval: str = "1h",
                                 start_time: Optional[int] = None,
                                 end_time: Optional[int] = None) -> List[MarketData]:
        """Get candle data for a coin.
        
        Args:
            coin: Coin symbol (e.g., "BTC")
            interval: Candle interval (e.g., "1h", "4h", "1d")
            start_time: Start timestamp in seconds
            end_time: End timestamp in seconds
        """
        endpoint = "/info"
        params = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time * 1000 if start_time else None,
                "endTime": end_time * 1000 if end_time else None
            }
        }
        
        data = await self._make_request(endpoint, params)
        
        candles = []
        for item in data:
            candles.append(MarketData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=coin,
                open=float(item["o"]),
                high=float(item["h"]),
                low=float(item["l"]),
                close=float(item["c"]),
                volume=float(item["v"]),
                quote_volume=float(item.get("n", 0)),
                trades=int(item.get("trades", 0))
            ))
        
        return candles
    
    async def get_all_mids(self) -> Dict[str, float]:
        """Get all mid prices."""
        endpoint = "/info"
        params = {"type": "allMids"}
        
        data = await self._make_request(endpoint, params)
        return {k: float(v) for k, v in data.items()}
    
    async def get_orderbook(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get orderbook for a coin."""
        endpoint = "/info"
        params = {
            "type": "l2Book",
            "coin": coin
        }
        
        return await self._make_request(endpoint, params)
    
    async def get_user_state(self, address: Optional[str] = None) -> Dict[str, Any]:
        """Get user state including positions and balances."""
        if not address:
            address = self.public_key
        
        if not address:
            raise ValueError("No address provided and no public key configured")
        
        endpoint = "/info"
        params = {
            "type": "clearinghouseState",
            "user": address
        }
        
        return await self._make_request(endpoint, params)
    
    async def place_order(self, coin: str, side: str, size: float, 
                         price: Optional[float] = None,
                         order_type: str = "market") -> Dict[str, Any]:
        """Place an order.
        
        WARNING: This method is disabled by default. Set LIVE_TRADING_ENABLED=true to enable.
        
        TODO: Implement actual order signing and submission when live trading is enabled.
        For now, this returns a mock response for paper trading.
        """
        if not self.trading_enabled:
            logger.warning("Live trading is disabled. Returning mock order response.")
            return {
                "status": "mock",
                "coin": coin,
                "side": side,
                "size": size,
                "price": price,
                "order_type": order_type,
                "message": "Live trading disabled - this is a mock response"
            }
        
        # TODO: Implement actual order signing and submission
        # This requires implementing the Hyperliquid signing protocol
        raise NotImplementedError(
            "Live order submission not yet implemented. "
            "Please use paper trading mode."
        )
    
    async def cancel_order(self, coin: str, oid: int) -> Dict[str, Any]:
        """Cancel an order.
        
        WARNING: This method is disabled by default.
        """
        if not self.trading_enabled:
            logger.warning("Live trading is disabled. Cannot cancel orders.")
            return {"status": "error", "message": "Live trading disabled"}
        
        raise NotImplementedError("Live order cancellation not yet implemented.")
    
    async def cancel_all_orders(self, coin: Optional[str] = None) -> Dict[str, Any]:
        """Cancel all orders for a coin or all coins.
        
        WARNING: This method is disabled by default.
        """
        if not self.trading_enabled:
            logger.warning("Live trading is disabled. Cannot cancel orders.")
            return {"status": "error", "message": "Live trading disabled"}
        
        raise NotImplementedError("Live order cancellation not yet implemented.")