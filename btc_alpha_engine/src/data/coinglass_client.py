"""CoinGlass API client for derivatives data."""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential

from src.common.config import get_settings
from src.common.logging import get_logger
from src.common.types import (
    FundingData,
    LiquidationData,
    LongShortRatioData,
    OpenInterestData,
    TakerFlowData,
)

logger = get_logger(__name__)


class RateLimiter:
    """Simple rate limiter for API calls."""
    
    def __init__(self, calls_per_minute: int = 100):
        self.calls_per_minute = calls_per_minute
        self.calls: List[float] = []
    
    async def acquire(self) -> None:
        """Acquire permission to make an API call."""
        now = time.time()
        
        # Remove calls older than 1 minute
        self.calls = [call_time for call_time in self.calls if now - call_time < 60]
        
        # If we're at capacity, wait
        if len(self.calls) >= self.calls_per_minute:
            wait_time = 60 - (now - self.calls[0])
            if wait_time > 0:
                await asyncio.sleep(wait_time)
        
        # Record this call
        self.calls.append(now)


class CoinGlassClient:
    """Client for CoinGlass derivatives data API."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config_manager = self.settings.coinglass
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.config_manager.base_url,
            timeout=self.config_manager.timeout,
        )
        
        # Rate limiter
        self.rate_limiter = RateLimiter(self.config_manager.rate_limit)
        
        # Headers
        self.headers = {
            "accept": "application/json",
            "coinglassSecret": self.config_manager.api_key or "",
        }
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make a rate-limited API request with retry logic."""
        await self.rate_limiter.acquire()
        
        try:
            response = await self.client.get(
                endpoint,
                params=params,
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(
                "HTTP error in CoinGlass API request",
                endpoint=endpoint,
                status_code=e.response.status_code,
                error=str(e)
            )
            raise
        except Exception as e:
            logger.error(
                "Error in CoinGlass API request",
                endpoint=endpoint,
                error=str(e)
            )
            raise
    
    async def get_funding_ohlc(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[FundingData]:
        """Get funding rate OHLC data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            timeframe: Timeframe (1h, 4h, etc.)
            limit: Number of data points
            
        Returns:
            List of funding data points
        """
        endpoint = "/v2/futures/fundingRate/ohlc-history"
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        try:
            data = await self._make_request(endpoint, params)
            
            if not data.get("success", False):
                raise ValueError(f"API request failed: {data.get('message', 'Unknown error')}")
            
            result = data.get("data", [])
            funding_data: List[FundingData] = []
            
            for item in result:
                funding_data.append({
                    "timestamp": datetime.fromtimestamp(item["timestamp"] / 1000),
                    "funding_rate": float(item["fundingRate"]),
                    "predicted_rate": float(item.get("predictedRate", 0)) if item.get("predictedRate") is not None else None,
                    "payment_interval": int(item.get("paymentInterval", 0)) if item.get("paymentInterval") is not None else None,
                })
            
            return funding_data
            
        except Exception as e:
            logger.error("Failed to get funding OHLC data", error=str(e))
            raise
    
    async def get_oi_ohlc(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[OpenInterestData]:
        """Get open interest OHLC data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            timeframe: Timeframe (1h, 4h, etc.)
            limit: Number of data points
            
        Returns:
            List of open interest data points
        """
        endpoint = "/v2/futures/openInterest/ohlc-history"
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        try:
            data = await self._make_request(endpoint, params)
            
            if not data.get("success", False):
                raise ValueError(f"API request failed: {data.get('message', 'Unknown error')}")
            
            result = data.get("data", [])
            oi_data: List[OpenInterestData] = []
            
            for item in result:
                oi_data.append({
                    "timestamp": datetime.fromtimestamp(item["timestamp"] / 1000),
                    "open_interest": float(item["openInterest"]),
                    "oi_change_1h": float(item.get("oiChange1h", 0)) if item.get("oiChange1h") is not None else None,
                    "oi_change_4h": float(item.get("oiChange4h", 0)) if item.get("oiChange4h") is not None else None,
                    "oi_change_24h": float(item.get("oiChange24h", 0)) if item.get("oiChange24h") is not None else None,
                })
            
            return oi_data
            
        except Exception as e:
            logger.error("Failed to get open interest OHLC data", error=str(e))
            raise
    
    async def get_liquidation_history(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[LiquidationData]:
        """Get liquidation history data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            timeframe: Timeframe (1h, 4h, etc.)
            limit: Number of data points
            
        Returns:
            List of liquidation data points
        """
        endpoint = "/v2/futures/liquidation/history"
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        try:
            data = await self._make_request(endpoint, params)
            
            if not data.get("success", False):
                raise ValueError(f"API request failed: {data.get('message', 'Unknown error')}")
            
            result = data.get("data", [])
            liquidation_data: List[LiquidationData] = []
            
            for item in result:
                liquidation_data.append({
                    "timestamp": datetime.fromtimestamp(item["timestamp"] / 1000),
                    "long_liquidations": float(item["longLiquidations"]),
                    "short_liquidations": float(item["shortLiquidations"]),
                    "total_liquidations": float(item["totalLiquidations"]),
                })
            
            return liquidation_data
            
        except Exception as e:
            logger.error("Failed to get liquidation history data", error=str(e))
            raise
    
    async def get_long_short_ratio(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[LongShortRatioData]:
        """Get long/short ratio data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            timeframe: Timeframe (1h, 4h, etc.)
            limit: Number of data points
            
        Returns:
            List of long/short ratio data points
        """
        endpoint = "/v2/futures/longShortRatio"
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        try:
            data = await self._make_request(endpoint, params)
            
            if not data.get("success", False):
                raise ValueError(f"API request failed: {data.get('message', 'Unknown error')}")
            
            result = data.get("data", [])
            ratio_data: List[LongShortRatioData] = []
            
            for item in result:
                ratio_data.append({
                    "timestamp": datetime.fromtimestamp(item["timestamp"] / 1000),
                    "long_ratio": float(item["longRatio"]),
                    "short_ratio": float(item["shortRatio"]),
                    "long_short_ratio": float(item["longShortRatio"]),
                    "top_trader_long_ratio": float(item.get("topTraderLongRatio", 0)) if item.get("topTraderLongRatio") is not None else None,
                    "top_trader_short_ratio": float(item.get("topTraderShortRatio", 0)) if item.get("topTraderShortRatio") is not None else None,
                })
            
            return ratio_data
            
        except Exception as e:
            logger.error("Failed to get long/short ratio data", error=str(e))
            raise
    
    async def get_taker_buy_sell(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> List[TakerFlowData]:
        """Get taker buy/sell ratio data.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            timeframe: Timeframe (1h, 4h, etc.)
            limit: Number of data points
            
        Returns:
            List of taker flow data points
        """
        endpoint = "/v2/futures/takerBuySellRatio"
        params = {
            "symbol": symbol,
            "exchange": exchange,
            "timeframe": timeframe,
            "limit": limit
        }
        
        try:
            data = await self._make_request(endpoint, params)
            
            if not data.get("success", False):
                raise ValueError(f"API request failed: {data.get('message', 'Unknown error')}")
            
            result = data.get("data", [])
            flow_data: List[TakerFlowData] = []
            
            for item in result:
                flow_data.append({
                    "timestamp": datetime.fromtimestamp(item["timestamp"] / 1000),
                    "buy_volume": float(item["buyVolume"]),
                    "sell_volume": float(item["sellVolume"]),
                    "taker_buy_ratio": float(item["takerBuyRatio"]),
                    "taker_sell_ratio": float(item["takerSellRatio"]),
                })
            
            return flow_data
            
        except Exception as e:
            logger.error("Failed to get taker buy/sell data", error=str(e))
            raise
    
    async def get_all_derivatives_data(
        self,
        symbol: str = "BTC",
        exchange: str = "binance",
        timeframe: str = "1h",
        limit: int = 200
    ) -> Dict[str, Any]:
        """Get all derivatives data in one call.
        
        Args:
            symbol: Trading symbol
            exchange: Exchange name
            timeframe: Timeframe (1h, 4h, etc.)
            limit: Number of data points
            
        Returns:
            Dictionary with all derivatives data
        """
        try:
            # Run all requests concurrently
            results = await asyncio.gather(
                self.get_funding_ohlc(symbol, exchange, timeframe, limit),
                self.get_oi_ohlc(symbol, exchange, timeframe, limit),
                self.get_liquidation_history(symbol, exchange, timeframe, limit),
                self.get_long_short_ratio(symbol, exchange, timeframe, limit),
                self.get_taker_buy_sell(symbol, exchange, timeframe, limit),
                return_exceptions=True
            )
            
            # Process results
            all_data = {}
            keys = ["funding", "oi", "liquidation", "long_short", "taker_flow"]
            
            for i, (key, result) in enumerate(zip(keys, results)):
                if isinstance(result, Exception):
                    logger.error(f"Failed to fetch {key} data", error=str(result))
                    all_data[key] = []
                else:
                    all_data[key] = result
            
            return all_data
            
        except Exception as e:
            logger.error("Failed to get all derivatives data", error=str(e))
            raise