import asyncio
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import httpx
from src.common.config import load_settings
from src.common.logging import get_logger

logger = get_logger(__name__)


class CoinGlassClient:
    """Client for CoinGlass API with rate limiting and retry logic."""
    
    def __init__(self):
        self.settings = load_settings()
        self.api_key = self.settings.coinglass.api_key
        self.base_url = self.settings.coinglass.base_url
        self.timeout = self.settings.coinglass.timeout
        self.retry_attempts = self.settings.coinglass.retry_attempts
        self.retry_backoff = self.settings.coinglass.retry_backoff
        
        # Rate limiting
        self.rate_limit = self.settings.coinglass.rate_limit
        self.request_interval = 60.0 / self.rate_limit
        self.last_request_time: Optional[float] = None
        
        self.client: Optional[httpx.AsyncClient] = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self.client is None:
            self.client = httpx.AsyncClient(
                timeout=self.timeout,
                headers={
                    "accept": "application/json",
                    "coinglassSecret": self.api_key,
                }
            )
        return self.client
    
    async def _rate_limit(self) -> None:
        if self.last_request_time is not None:
            elapsed = time.time() - self.last_request_time
            if elapsed < self.request_interval:
                await asyncio.sleep(self.request_interval - elapsed)
        self.last_request_time = time.time()
    
    async def _make_request(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        client = await self._get_client()
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                await self._rate_limit()
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                logger.warning(f"HTTP error on attempt {attempt + 1}: {e.response.status_code}")
                if e.response.status_code == 429:  # Rate limited
                    wait_time = (attempt + 1) * self.retry_backoff * 2
                    logger.info(f"Rate limited, waiting {wait_time}s")
                    await asyncio.sleep(wait_time)
                elif e.response.status_code >= 500:
                    await asyncio.sleep(self.retry_backoff * (attempt + 1))
                else:
                    raise
            except Exception as e:
                logger.warning(f"Request error on attempt {attempt + 1}: {e}")
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.retry_backoff * (attempt + 1))
        
        logger.error(f"Failed to fetch {endpoint} after {self.retry_attempts} attempts")
        return None
    
    async def get_funding_ohlc(
        self,
        symbol: str = "BTC",
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get funding rate OHLC data."""
        endpoint = f"/v2/futures/fundingRate/ohlc-history"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        response = await self._make_request(endpoint, params)
        if response and "data" in response:
            return response["data"]
        return []
    
    async def get_oi_ohlc(
        self,
        symbol: str = "BTC",
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get open interest OHLC data."""
        endpoint = f"/v2/futures/openInterest/ohlc-history"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        response = await self._make_request(endpoint, params)
        if response and "data" in response:
            return response["data"]
        return []
    
    async def get_liquidation_history(
        self,
        symbol: str = "BTC",
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get liquidation history data."""
        endpoint = f"/v2/futures/liquidationHistory"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        response = await self._make_request(endpoint, params)
        if response and "data" in response:
            return response["data"]
        return []
    
    async def get_long_short_ratio(
        self,
        symbol: str = "BTC",
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get long/short ratio data."""
        endpoint = f"/v2/futures/longShortRatio"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        response = await self._make_request(endpoint, params)
        if response and "data" in response:
            return response["data"]
        return []
    
    async def get_taker_buy_sell(
        self,
        symbol: str = "BTC",
        interval: str = "h1",
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get taker buy/sell volume data."""
        endpoint = f"/v2/futures/takerBuySellVolume"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        response = await self._make_request(endpoint, params)
        if response and "data" in response:
            return response["data"]
        return []
    
    async def close(self) -> None:
        if self.client:
            await self.client.aclose()
            self.client = None
