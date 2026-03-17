from typing import Any, Dict, List, Optional
import asyncio
import time
from datetime import datetime, timedelta
import httpx

from src.common.config import get_settings
from src.common.types import (
    FundingData,
    OpenInterestData,
    LiquidationData,
    LongShortRatio,
    TakerFlowData,
    PriceBar
)
from src.common.logging_config import get_logger


logger = get_logger(__name__)


class RateLimiter:
    """Simple rate limiter for API requests."""
    
    def __init__(self, requests_per_minute: int):
        self.requests_per_minute = requests_per_minute
        self.interval = 60.0 / requests_per_minute
        self.last_request_time = 0.0
    
    async def wait(self):
        """Wait if necessary to respect rate limits."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.interval:
            sleep_time = self.interval - elapsed
            await asyncio.sleep(sleep_time)
        self.last_request_time = time.time()


class CoinGlassClient:
    """CoinGlass API client for derivatives data."""
    
    def __init__(self):
        self.settings = get_settings().coinglass
        self.rate_limiter = RateLimiter(self.settings.rate_limit)
        self.client = httpx.AsyncClient(
            timeout=self.settings.timeout,
            headers={"Accept": "application/json"}
        )
        if self.settings.api_key:
            self.client.headers["coinglassSecret"] = self.settings.api_key
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make a rate-limited request to the CoinGlass API."""
        await self.rate_limiter.wait()
        
        url = f"{self.settings.base_url}/{endpoint}"
        retries = 0
        
        while retries <= self.settings.retry_attempts:
            try:
                response = await self.client.get(url, params=params)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                retries += 1
                if retries > self.settings.retry_attempts:
                    logger.error(f"Failed to fetch {url} after {retries} attempts: {e}")
                    raise
                
                backoff = self.settings.retry_backoff * (2 ** (retries - 1))
                logger.warning(f"Request failed, retrying in {backoff}s: {e}")
                await asyncio.sleep(backoff)
    
    async def get_funding_history(self, symbol: str = "BTC", limit: int = 200) -> List[FundingData]:
        """Get funding rate history."""
        params = {"symbol": symbol, "limit": limit}
        data = await self._make_request("funding-history", params)
        
        result = []
        if "data" in data and isinstance(data["data"], list):
            for item in data["data"]:
                try:
                    result.append(FundingData(
                        timestamp=datetime.fromtimestamp(item["time"] / 1000),
                        funding_rate=float(item["rate"]),
                        symbol=symbol
                    ))
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid funding data item: {e}")
        
        return result
    
    async def get_open_interest_history(self, symbol: str = "BTC", limit: int = 200) -> List[OpenInterestData]:
        """Get open interest history."""
        params = {"symbol": symbol, "limit": limit}
        data = await self._make_request("open-interest-history", params)
        
        result = []
        if "data" in data and isinstance(data["data"], list):
            for item in data["data"]:
                try:
                    result.append(OpenInterestData(
                        timestamp=datetime.fromtimestamp(item["time"] / 1000),
                        open_interest=float(item["oi"]),
                        symbol=symbol
                    ))
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid OI data item: {e}")
        
        return result
    
    async def get_liquidation_history(self, symbol: str = "BTC", limit: int = 200) -> List[LiquidationData]:
        """Get liquidation history."""
        params = {"symbol": symbol, "limit": limit}
        data = await self._make_request("liquidation-history", params)
        
        result = []
        if "data" in data and isinstance(data["data"], list):
            for item in data["data"]:
                try:
                    result.append(LiquidationData(
                        timestamp=datetime.fromtimestamp(item["time"] / 1000),
                        long_liquidations=float(item["longLiquidation"]),
                        short_liquidations=float(item["shortLiquidation"]),
                        symbol=symbol
                    ))
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid liquidation data item: {e}")
        
        return result
    
    async def get_long_short_ratio(self, symbol: str = "BTC", limit: int = 200) -> List[LongShortRatio]:
        """Get long/short ratio history."""
        params = {"symbol": symbol, "limit": limit}
        data = await self._make_request("long-short-ratio-history", params)
        
        result = []
        if "data" in data and isinstance(data["data"], list):
            for item in data["data"]:
                try:
                    result.append(LongShortRatio(
                        timestamp=datetime.fromtimestamp(item["time"] / 1000),
                        long_ratio=float(item["longRatio"]),
                        short_ratio=float(item["shortRatio"]),
                        symbol=symbol
                    ))
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid long/short ratio data item: {e}")
        
        return result
    
    async def get_taker_buy_sell_volume(self, symbol: str = "BTC", limit: int = 200) -> List[TakerFlowData]:
        """Get taker buy/sell volume history."""
        params = {"symbol": symbol, "limit": limit}
        data = await self._make_request("taker-buy-sell-volume", params)
        
        result = []
        if "data" in data and isinstance(data["data"], list):
            for item in data["data"]:
                try:
                    result.append(TakerFlowData(
                        timestamp=datetime.fromtimestamp(item["time"] / 1000),
                        buy_volume=float(item["buyVolume"]),
                        sell_volume=float(item["sellVolume"]),
                        symbol=symbol
                    ))
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid taker flow data item: {e}")
        
        return result
    
    async def get_price_history(self, symbol: str = "BTC", limit: int = 200) -> List[PriceBar]:
        """Get price history."""
        params = {"symbol": symbol, "limit": limit}
        data = await self._make_request("price-history", params)
        
        result = []
        if "data" in data and isinstance(data["data"], list):
            for item in data["data"]:
                try:
                    result.append(PriceBar(
                        timestamp=datetime.fromtimestamp(item["time"] / 1000),
                        open=float(item["open"]),
                        high=float(item["high"]),
                        low=float(item["low"]),
                        close=float(item["close"]),
                        volume=float(item["volume"]),
                        symbol=symbol
                    ))
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid price data item: {e}")
        
        return result