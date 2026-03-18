"""Hyperliquid API client for trading and market data."""
import asyncio
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData


logger = get_logger(__name__)


class HyperliquidClient:
    """Client for Hyperliquid API with paper trading support."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.live_trading_enabled = self.settings.live_trading_enabled
        
        # Use testnet by default, mainnet only if live trading is enabled
        if self.live_trading_enabled:
            self.base_url = self.config["mainnet_url"]
            logger.warning("LIVE TRADING ENABLED - Using Hyperliquid mainnet")
        else:
            self.base_url = self.config["testnet_url"]
            logger.info("Paper mode - Using Hyperliquid testnet")
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={"Content-Type": "application/json"},
        )
        
        # TODO: Add wallet authentication when live trading is enabled
        # This is intentionally left as a placeholder with clear documentation
        # as wallet setup requires manual user intervention
        self.wallet = None
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    def _wait_for_rate_limit(self) -> None:
        """Wait if necessary to respect rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.5  # 2 requests per second max
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def _make_request(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        self._wait_for_rate_limit()
        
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
    
    async def get_candles(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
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
        
        result = []
        for item in response:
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
    
    async def get_market_info(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get market information for a coin."""
        payload = {"type": "metaAndAssetCtxs"}
        response = await self._make_request("/info", payload)
        
        # Find the specific coin in the response
        for asset in response.get("assetCtxs", []):
            if asset.get("coin") == coin:
                return asset
        
        return {}
    
    async def place_order(
        self,
        coin: str,
        side: str,
        size: float,
        price: Optional[float] = None,
        order_type: str = "market",
    ) -> Dict[str, Any]:
        """Place an order. Only works if live trading is enabled."""
        if not self.live_trading_enabled:
            logger.warning("Live trading is disabled. Order not placed.")
            return {"status": "rejected", "reason": "live_trading_disabled"}
        
        # TODO: Implement actual order placement with wallet signature
        # This requires wallet setup which is intentionally left for manual configuration
        logger.error("Live order placement not implemented. Please configure wallet first.")
        raise NotImplementedError("Live trading requires wallet configuration. See README for setup instructions.")
    
    async def get_positions(self, user_address: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get current positions."""
        if not user_address:
            logger.warning("No user address provided. Cannot fetch positions.")
            return []
        
        payload = {
            "type": "clearinghouseState",
            "user": user_address,
        }
        
        response = await self._make_request("/info", payload)
        return response.get("assetPositions", [])
