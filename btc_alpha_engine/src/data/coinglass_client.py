# src/data/coinglass_client.py
"""CoinGlass API client for derivatives data."""
import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import httpx
from pydantic import BaseModel

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import (
    FundingData, OpenInterestData, LiquidationData, 
    LongShortRatio, TakerFlow
)

logger = get_logger(__name__)


class CoinGlassClient:
    """CoinGlass API client with retry logic and rate limiting."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["coinglass"]
        self.base_url = self.config["base_url"]
        self.api_key = self.settings.coinglass_api_key
        self.rate_limit = self.config["rate_limit"]
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.endpoints = self.config.get("endpoints", {})
        self.last_request_time = 0
        
        self.client = httpx.AsyncClient(
            headers={
                "User-Agent": "BTC-Alpha-Engine/0.1.0",
                "Content-Type": "application/json",
                "apikey": self.api_key if self.api_key else ""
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
        min_interval = 60.0 / self.rate_limit
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                response = await self.client.get(url, params=params)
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
    
    async def get_funding_ohlc(self, symbol: str = "BTC", interval: str = "1h", 
                              limit: int = 1000) -> List[FundingData]:
        """Get funding rate OHLC data."""
        endpoint = self.endpoints.get("funding_ohlc", "/funding/ohlc-history")
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request(endpoint, params)
        
        funding_data = []
        for item in data.get("data", []):
            funding_data.append(FundingData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=symbol,
                funding_rate=float(item["c"]),
                mark_price=float(item.get("markPrice", 0)),
                index_price=float(item.get("indexPrice", 0)),
                open_interest=float(item.get("openInterest", 0))
            ))
        
        return funding_data
    
    async def get_oi_ohlc(self, symbol: str = "BTC", interval: str = "1h",
                         limit: int = 1000) -> List[OpenInterestData]:
        """Get open interest OHLC data."""
        endpoint = self.endpoints.get("oi_ohlc", "/open-interest/ohlc-history")
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request(endpoint, params)
        
        oi_data = []
        for item in data.get("data", []):
            oi_data.append(OpenInterestData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=symbol,
                open_interest=float(item["c"]),
                volume=float(item.get("v", 0)),
                price=float(item.get("closePrice", 0))
            ))
        
        return oi_data
    
    async def get_liquidation_history(self, symbol: str = "BTC", interval: str = "1h",
                                    limit: int = 1000) -> List[LiquidationData]:
        """Get liquidation history data."""
        endpoint = self.endpoints.get("liquidation_history", "/liquidation/history")
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request(endpoint, params)
        
        liquidation_data = []
        for item in data.get("data", []):
            liquidation_data.append(LiquidationData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=symbol,
                side=item.get("side", "unknown"),
                quantity=float(item["liquidationVol"]),
                price=float(item["price"]),
                usd_value=float(item.get("usdValue", 0))
            ))
        
        return liquidation_data
    
    async def get_long_short_ratio(self, symbol: str = "BTC", interval: str = "1h",
                                 limit: int = 1000) -> List[LongShortRatio]:
        """Get long/short ratio data."""
        endpoint = self.endpoints.get("long_short_ratio", "/long-short-ratio/history")
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request(endpoint, params)
        
        ratios = []
        for item in data.get("data", []):
            ratios.append(LongShortRatio(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=symbol,
                long_short_ratio=float(item["longShortRatio"]),
                long_account_pct=float(item["longAccount"]),
                short_account_pct=float(item["shortAccount"]),
                long_position_pct=float(item["longPosition"]),
                short_position_pct=float(item["shortPosition"])
            ))
        
        return ratios
    
    async def get_taker_buy_sell(self, symbol: str = "BTC", interval: str = "1h",
                               limit: int = 1000) -> List[TakerFlow]:
        """Get taker buy/sell flow data."""
        endpoint = self.endpoints.get("taker_buy_sell", "/taker-buy-sell/history")
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request(endpoint, params)
        
        flows = []
        for item in data.get("data", []):
            flows.append(TakerFlow(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=symbol,
                buy_volume=float(item["buyVol"]),
                sell_volume=float(item["sellVol"]),
                buy_sell_ratio=float(item["ratio"]),
                buy_notional=float(item.get("buyAmount", 0)),
                sell_notional=float(item.get("sellAmount", 0))
            ))
        
        return flows
    
    async def get_all_derivatives_data(self, symbol: str = "BTC", interval: str = "1h",
                                     limit: int = 1000) -> Dict[str, List]:
        """Get all derivatives data in one call."""
        return {
            "funding": await self.get_funding_ohlc(symbol, interval, limit),
            "oi": await self.get_oi_ohlc(symbol, interval, limit),
            "liquidations": await self.get_liquidation_history(symbol, interval, limit),
            "long_short": await self.get_long_short_ratio(symbol, interval, limit),
            "taker_flow": await self.get_taker_buy_sell(symbol, interval, limit)
        }