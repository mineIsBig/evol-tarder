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
        self.last_request_time = 0
        
        self.headers = {
            "User-Agent": "BTC-Alpha-Engine/0.1.0",
            "Content-Type": "application/json",
        }
        if self.api_key:
            self.headers["apikey"] = self.api_key
    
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
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        url,
                        headers=self.headers,
                        params=params,
                        timeout=self.timeout
                    )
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
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request("funding_rate/history", params)
        
        funding_data = []
        for item in data.get("data", []):
            funding_data.append(FundingData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item["s"],
                funding_rate=float(item["f"]),
                mark_price=float(item.get("m", 0)),
                index_price=float(item.get("i", 0)),
                open_interest=float(item.get("o", 0))
            ))
        
        return funding_data
    
    async def get_oi_ohlc(self, symbol: str = "BTC", interval: str = "1h",
                         limit: int = 1000) -> List[OpenInterestData]:
        """Get open interest OHLC data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request("open_interest/history", params)
        
        oi_data = []
        for item in data.get("data", []):
            oi_data.append(OpenInterestData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item["s"],
                open_interest=float(item["o"]),
                volume=float(item.get("v", 0)),
                price=float(item.get("p", 0))
            ))
        
        return oi_data
    
    async def get_liquidation_history(self, symbol: str = "BTC", interval: str = "1h",
                                    limit: int = 1000) -> List[LiquidationData]:
        """Get liquidation history data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request("liquidation/history", params)
        
        liquidation_data = []
        for item in data.get("data", []):
            # Process long liquidations
            if "la" in item and item["la"] > 0:
                liquidation_data.append(LiquidationData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=item["s"],
                    side="long",
                    quantity=float(item["la"]),
                    price=float(item.get("lp", 0)),
                    usd_value=float(item.get("lu", 0))
                ))
            
            # Process short liquidations
            if "sa" in item and item["sa"] > 0:
                liquidation_data.append(LiquidationData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=item["s"],
                    side="short",
                    quantity=float(item["sa"]),
                    price=float(item.get("sp", 0)),
                    usd_value=float(item.get("su", 0))
                ))
        
        return liquidation_data
    
    async def get_long_short_ratio(self, symbol: str = "BTC", interval: str = "1h",
                                  limit: int = 1000) -> List[LongShortRatio]:
        """Get long/short ratio data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request("long_short_ratio/history", params)
        
        ratios = []
        for item in data.get("data", []):
            ratios.append(LongShortRatio(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item["s"],
                long_short_ratio=float(item["r"]),
                long_account_pct=float(item["la"]),
                short_account_pct=float(item["sa"]),
                long_position_pct=float(item["lp"]),
                short_position_pct=float(item["sp"])
            ))
        
        return ratios
    
    async def get_taker_buy_sell(self, symbol: str = "BTC", interval: str = "1h",
                                limit: int = 1000) -> List[TakerFlow]:
        """Get taker buy/sell flow data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = await self._make_request("taker_flow/history", params)
        
        flows = []
        for item in data.get("data", []):
            flows.append(TakerFlow(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item["s"],
                buy_volume=float(item["bv"]),
                sell_volume=float(item["sv"]),
                buy_sell_ratio=float(item["r"]),
                buy_notional=float(item.get("bn", 0)),
                sell_notional=float(item.get("sn", 0))
            ))
        
        return flows
    
    async def close(self):
        """Close client connections."""
        pass  # httpx.AsyncClient handles cleanup automatically
