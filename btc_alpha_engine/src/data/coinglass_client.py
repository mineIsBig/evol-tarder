import asyncio
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx

from src.common.config import load_settings
from src.common.logging import get_logger


logger = get_logger(__name__)


class RateLimiter:
    """Simple rate limiter for API calls."""
    
    def __init__(self, requests_per_minute: int):
        self.requests_per_minute = requests_per_minute
        self.interval = 60.0 / requests_per_minute
        self.last_request_time = 0.0
    
    async def wait_if_needed(self):
        """Wait if rate limit would be exceeded."""
        now = time.time()
        elapsed = now - self.last_request_time
        
        if elapsed < self.interval:
            sleep_time = self.interval - elapsed
            await asyncio.sleep(sleep_time)
        
        self.last_request_time = time.time()


class CoinGlassClient:
    """CoinGlass API client for derivatives data."""
    
    def __init__(self):
        self.settings = load_settings()
        self.base_url = self.settings.coinglass.base_url
        self.api_key = self.settings.coinglass.api_key
        self.timeout = self.settings.coinglass.timeout
        self.retry_attempts = self.settings.coinglass.retry_attempts
        self.retry_backoff = self.settings.coinglass.retry_backoff
        
        self.rate_limiter = RateLimiter(self.settings.coinglass.rate_limit)
        
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={
                "accept": "application/json",
                "coinglassSecret": self.api_key or "",
            }
        )
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Optional[Dict]:
        """Make a request with retry logic."""
        for attempt in range(self.retry_attempts):
            try:
                await self.rate_limiter.wait_if_needed()
                
                response = await self.client.get(endpoint, params=params)
                response.raise_for_status()
                
                return response.json()
            except Exception as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{self.retry_attempts}): {e}")
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.retry_backoff * (2 ** attempt))
                else:
                    logger.error(f"Request failed after {self.retry_attempts} attempts: {e}")
                    return None
        
        return None
    
    async def get_funding_ohlc(self, symbol: str = "BTC", timeframe: str = "1h", 
                              limit: int = 100) -> Optional[List[Dict]]:
        """Get funding rate OHLC data."""
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit,
        }
        
        response = await self._make_request("/funding-history-ohlc", params)
        if response and "data" in response:
            return response["data"]
        
        return None
    
    async def get_oi_ohlc(self, symbol: str = "BTC", timeframe: str = "1h", 
                         limit: int = 100) -> Optional[List[Dict]]:
        """Get open interest OHLC data."""
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit,
        }
        
        response = await self._make_request("/open-interest-ohlc", params)
        if response and "data" in response:
            return response["data"]
        
        return None
    
    async def get_liquidation_history(self, symbol: str = "BTC", timeframe: str = "1h", 
                                    limit: int = 100) -> Optional[List[Dict]]:
        """Get liquidation history data."""
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit,
        }
        
        response = await self._make_request("/liquidation-history", params)
        if response and "data" in response:
            return response["data"]
        
        return None
    
    async def get_long_short_ratio(self, symbol: str = "BTC", timeframe: str = "1h", 
                                 limit: int = 100) -> Optional[List[Dict]]:
        """Get long/short ratio data."""
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit,
        }
        
        response = await self._make_request("/long-short-ratio-ohlc", params)
        if response and "data" in response:
            return response["data"]
        
        return None
    
    async def get_taker_buy_sell(self, symbol: str = "BTC", timeframe: str = "1h", 
                               limit: int = 100) -> Optional[List[Dict]]:
        """Get taker buy/sell volume data."""
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit,
        }
        
        response = await self._make_request("/taker-buy-sell-volume-ohlc", params)
        if response and "data" in response:
            return response["data"]
        
        return None
