"""CoinGlass API client for derivatives data."""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from ..common.logging import get_logger
from ..common.config import get_settings


logger = get_logger(__name__)


class CoinGlassClient:
    """Client for CoinGlass derivatives data API."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize CoinGlass client."""
        self.settings = get_settings()
        self.api_key = api_key or self.settings.coinglass_api_key
        self.base_url = "https://open-api.coinglass.com/public"
        self.rate_limit = 100  # requests per minute
        self.last_request_time = 0.0
        self.request_count = 0
        
        if not self.api_key:
            logger.warning("CoinGlass API key not provided - some endpoints may be unavailable")
    
    async def _rate_limit_wait(self) -> None:
        """Enforce rate limiting."""
        now = time.time()
        elapsed = now - self.last_request_time
        
        # Reset counter if more than a minute has passed
        if elapsed > 60:
            self.request_count = 0
            self.last_request_time = now
        
        # If we've hit the rate limit, wait
        if self.request_count >= self.rate_limit:
            sleep_time = 60 - elapsed
            if sleep_time > 0:
                logger.info(f"Rate limit reached, sleeping for {sleep_time:.2f} seconds")
                await asyncio.sleep(sleep_time)
            self.request_count = 0
            self.last_request_time = time.time()
        
        self.request_count += 1
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True
    )
    async def _make_request(
        self, 
        endpoint: str, 
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make HTTP request to CoinGlass API with retry logic."""
        await self._rate_limit_wait()
        
        headers = {
            "accept": "application/json",
            "coinglassSecret": self.api_key or "",
        }
        
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        logger.debug(f"Making request to {url} with params: {params}")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
                logger.debug(f"Response received: {data}")
                return data
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
                raise
            except Exception as e:
                logger.error(f"Request failed: {str(e)}")
                raise
    
    async def get_funding_rate_ohlc(
        self, 
        symbol: str = "BTC", 
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get funding rate OHLC data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        try:
            response = await self._make_request("funding/ohlc", params)
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Failed to get funding rate OHLC: {e}")
            return []
    
    async def get_open_interest_ohlc(
        self, 
        symbol: str = "BTC", 
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get open interest OHLC data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        try:
            response = await self._make_request("openInterest/ohlc", params)
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Failed to get open interest OHLC: {e}")
            return []
    
    async def get_liquidation_history(
        self, 
        symbol: str = "BTC", 
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get liquidation history data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        try:
            response = await self._make_request("liquidation/history", params)
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Failed to get liquidation history: {e}")
            return []
    
    async def get_long_short_ratio(
        self, 
        symbol: str = "BTC", 
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get long/short ratio data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        try:
            response = await self._make_request("longShortRatio", params)
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Failed to get long/short ratio: {e}")
            return []
    
    async def get_taker_buy_sell_volume(
        self, 
        symbol: str = "BTC", 
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get taker buy/sell volume data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        try:
            response = await self._make_request("takerBuySellVolume", params)
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Failed to get taker buy/sell volume: {e}")
            return []
    
    async def get_all_derivatives_data(
        self, 
        symbol: str = "BTC", 
        interval: str = "h1",
        limit: int = 100
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Get all derivatives data in one call."""
        tasks = [
            self.get_funding_rate_ohlc(symbol, interval, limit),
            self.get_open_interest_ohlc(symbol, interval, limit),
            self.get_liquidation_history(symbol, interval, limit),
            self.get_long_short_ratio(symbol, interval, limit),
            self.get_taker_buy_sell_volume(symbol, interval, limit),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return {
            "funding_rate": results[0] if not isinstance(results[0], Exception) else [],
            "open_interest": results[1] if not isinstance(results[1], Exception) else [],
            "liquidations": results[2] if not isinstance(results[2], Exception) else [],
            "long_short_ratio": results[3] if not isinstance(results[3], Exception) else [],
            "taker_volume": results[4] if not isinstance(results[4], Exception) else [],
        }


# Synchronous wrapper for easier use

class SyncCoinGlassClient:
    """Synchronous wrapper for CoinGlass client."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.client = CoinGlassClient(api_key)
        self._loop = asyncio.new_event_loop()
    
    def __getattr__(self, name: str):
        """Delegate to async client."""
        attr = getattr(self.client, name)
        if asyncio.iscoroutinefunction(attr):
            def sync_wrapper(*args, **kwargs):
                return self._run_async(attr(*args, **kwargs))
            return sync_wrapper
        return attr
    
    def _run_async(self, coro):
        """Run async coroutine in event loop."""
        return self._loop.run_until_complete(coro)
    
    def close(self):
        """Close event loop."""
        self._loop.close()
