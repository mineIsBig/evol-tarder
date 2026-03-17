import asyncio
import httpx
import time
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging

from src.common.config import load_config

logger = logging.getLogger(__name__)


class RateLimiter:
    def __init__(self, requests_per_minute: int = 100):
        self.requests_per_minute = requests_per_minute
        self.requests = []
        
    async def wait_if_needed(self):
        now = time.time()
        # Remove requests older than 1 minute
        self.requests = [req_time for req_time in self.requests if now - req_time < 60]
        
        if len(self.requests) >= self.requests_per_minute:
            # Wait until we can make another request
            oldest_request = min(self.requests)
            sleep_time = 60 - (now - oldest_request) + 0.1  # Add small buffer
            await asyncio.sleep(sleep_time)
            
        self.requests.append(now)


class CoinGlassClient:
    def __init__(self):
        config = load_config()
        self.data_config = config.get("data_sources", {}).get("coinglass", {})
        
        self.base_url = self.data_config.get("base_url", "https://open-api.coinglass.com/public")
        self.api_key = self.data_config.get("api_key", "")
        self.timeout = self.data_config.get("timeout_seconds", 30)
        self.retry_attempts = self.data_config.get("retry_attempts", 3)
        self.retry_backoff = self.data_config.get("retry_backoff_seconds", 1.0)
        
        if not self.api_key:
            logger.warning("CoinGlass API key not configured")
            
        self.rate_limiter = RateLimiter(self.data_config.get("rate_limit_per_minute", 100))
        
        # Create HTTP client
        self.client = httpx.AsyncClient(
            timeout=self.timeout,
            headers={
                "accept": "application/json",
                "coinglassSecret": self.api_key
            }
        )
        
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
        
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Optional[Dict]:
        """Make HTTP request with retry logic and rate limiting."""
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                await self.rate_limiter.wait_if_needed()
                response = await self.client.get(url, params=params)
                response.raise_for_status()
                return response.json()
                
            except httpx.HTTPStatusError as e:
                logger.warning(f"HTTP error {e.response.status_code} for {url}: {e}")
                if e.response.status_code == 429:  # Rate limit
                    wait_time = self.retry_backoff * (2 ** attempt)
                    logger.info(f"Rate limited, waiting {wait_time}s")
                    await asyncio.sleep(wait_time)
                    continue
                elif e.response.status_code >= 500:  # Server error
                    if attempt < self.retry_attempts - 1:
                        wait_time = self.retry_backoff * (2 ** attempt)
                        logger.info(f"Server error, retrying in {wait_time}s")
                        await asyncio.sleep(wait_time)
                        continue
                # For client errors or final attempt, re-raise
                raise
                
            except Exception as e:
                logger.error(f"Request failed for {url}: {e}")
                if attempt < self.retry_attempts - 1:
                    wait_time = self.retry_backoff * (2 ** attempt)
                    logger.info(f"Retrying in {wait_time}s")
                    await asyncio.sleep(wait_time)
                    continue
                raise
                
        return None
        
    async def get_funding_ohlc(self, symbol: str = "BTC", timeframe: str = "1h", 
                              limit: int = 1000) -> Optional[List[Dict]]:
        """Get funding rate OHLC data."""
        endpoint = self.data_config.get("endpoints", {}).get("funding_ohlc", "/v2/futures/fundingRate/ohlc-history")
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit
        }
        
        result = await self._make_request(endpoint, params)
        if result and result.get("success") and "data" in result:
            return result["data"]
        return None
        
    async def get_oi_ohlc(self, symbol: str = "BTC", timeframe: str = "1h", 
                         limit: int = 1000) -> Optional[List[Dict]]:
        """Get open interest OHLC data."""
        endpoint = self.data_config.get("endpoints", {}).get("oi_ohlc", "/v2/futures/openInterest/ohlc-history")
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit
        }
        
        result = await self._make_request(endpoint, params)
        if result and result.get("success") and "data" in result:
            return result["data"]
        return None
        
    async def get_liquidation_history(self, symbol: str = "BTC", timeframe: str = "1h", 
                                    limit: int = 1000) -> Optional[List[Dict]]:
        """Get liquidation history data."""
        endpoint = self.data_config.get("endpoints", {}).get("liquidation_history", "/v2/futures/liquidation/history")
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit
        }
        
        result = await self._make_request(endpoint, params)
        if result and result.get("success") and "data" in result:
            return result["data"]
        return None
        
    async def get_long_short_ratio(self, symbol: str = "BTC", timeframe: str = "1h", 
                                  limit: int = 1000) -> Optional[List[Dict]]:
        """Get long/short ratio data."""
        endpoint = self.data_config.get("endpoints", {}).get("long_short_ratio", "/v2/futures/longShortRatio")
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit
        }
        
        result = await self._make_request(endpoint, params)
        if result and result.get("success") and "data" in result:
            return result["data"]
        return None
        
    async def get_taker_buy_sell(self, symbol: str = "BTC", timeframe: str = "1h", 
                                limit: int = 1000) -> Optional[List[Dict]]:
        """Get taker buy/sell volume data."""
        endpoint = self.data_config.get("endpoints", {}).get("taker_buy_sell", "/v2/futures/takerBuySellVolume")
        params = {
            "symbol": symbol,
            "timeframe": timeframe,
            "limit": limit
        }
        
        result = await self._make_request(endpoint, params)
        if result and result.get("success") and "data" in result:
            return result["data"]
        return None
