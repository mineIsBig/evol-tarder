import asyncio
import time
from typing import Dict, List, Optional, Any
import httpx
from datetime import datetime, timedelta
import logging

from ..common.config import load_data_sources_config, load_settings
from ..common.types import Bar
from ..common.logging import get_logger


class RateLimiter:
    """Simple rate limiter for API calls."""
    
    def __init__(self, requests_per_minute: int):
        self.requests_per_minute = requests_per_minute
        self.interval = 60.0 / requests_per_minute
        self.last_request_time = 0.0
    
    async def wait_if_needed(self):
        """Wait if rate limit would be exceeded."""
        now = time.time()
        time_since_last = now - self.last_request_time
        
        if time_since_last < self.interval:
            sleep_time = self.interval - time_since_last
            await asyncio.sleep(sleep_time)
        
        self.last_request_time = time.time()


class CoinGlassClient:
    """CoinGlass API client for derivatives data."""
    
    def __init__(self):
        self.settings = load_settings()
        self.data_config = load_data_sources_config()
        self.logger = get_logger(__name__)
        
        # API configuration
        self.base_url = self.data_config["coinglass"]["base_url"]
        self.api_key = self.settings.coinglass_api_key
        self.timeout = self.data_config["coinglass"]["timeout"]
        self.retry_attempts = self.data_config["coinglass"]["retry_attempts"]
        self.retry_backoff = self.data_config["coinglass"]["retry_backoff"]
        
        # Rate limiting
        rate_limit = self.data_config["coinglass"]["rate_limit"]
        self.rate_limiter = RateLimiter(rate_limit)
        
        # HTTP client
        self.client = httpx.AsyncClient(
            timeout=self.timeout,
            headers={
                "accept": "application/json",
                "coinglassSecret": self.api_key or "",
            }
        )
        
        # Endpoints
        self.endpoints = self.data_config["coinglass"]["endpoints"]
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict:
        """Make API request with retry logic."""
        await self.rate_limiter.wait_if_needed()
        
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                response = await self.client.get(url, params=params)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as e:
                self.logger.warning(
                    f"API request failed (attempt {attempt + 1}/{self.retry_attempts}): {e}"
                )
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.retry_backoff * (2 ** attempt))
                else:
                    raise
        
        raise Exception(f"Failed to make request to {url} after {self.retry_attempts} attempts")
    
    async def get_funding_ohlc(
        self, 
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[Dict]:
        """Get funding rate OHLC data."""
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        response = await self._make_request(self.endpoints["funding_ohlc"], params)
        return response.get("data", [])
    
    async def get_oi_ohlc(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[Dict]:
        """Get open interest OHLC data."""
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        response = await self._make_request(self.endpoints["oi_ohlc"], params)
        return response.get("data", [])
    
    async def get_liquidation_history(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[Dict]:
        """Get liquidation history data."""
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        response = await self._make_request(self.endpoints["liquidation_history"], params)
        return response.get("data", [])
    
    async def get_long_short_ratio(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[Dict]:
        """Get long/short ratio data."""
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        response = await self._make_request(self.endpoints["long_short_ratio"], params)
        return response.get("data", [])
    
    async def get_taker_buy_sell(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[Dict]:
        """Get taker buy/sell ratio data."""
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        response = await self._make_request(self.endpoints["taker_buy_sell"], params)
        return response.get("data", [])
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
