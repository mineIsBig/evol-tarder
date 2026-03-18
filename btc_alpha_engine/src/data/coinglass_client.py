"""CoinGlass API client for derivatives data."""
import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import httpx
import pandas as pd
from pydantic import BaseModel, Field

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import (
    FundingData, OIData, LiquidationData, 
    LongShortData, TakerFlowData, MarketData
)

logger = get_logger(__name__)


class CoinGlassResponse(BaseModel):
    """Base model for CoinGlass API responses."""
    code: int = Field(default=0, description="Response code")
    msg: str = Field(default="", description="Response message")
    data: Optional[Dict[str, Any]] = Field(default=None, description="Response data")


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
        
        # Initialize HTTP client
        headers = {
            "User-Agent": "BTC-Alpha-Engine/0.1.0",
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["apikey"] = self.api_key
        
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers=headers,
        )
        
        logger.info("Initialized CoinGlass client")
    
    async def _rate_limit(self) -> None:
        """Apply rate limiting."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 60.0 / self.rate_limit
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            await asyncio.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make API request with retry logic."""
        await self._rate_limit()
        
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                response = await self.client.get(endpoint, params=params)
                response.raise_for_status()
                data = response.json()
                
                # Validate response structure
                if not isinstance(data, dict):
                    logger.warning(f"Unexpected response format: {data}")
                    data = {"code": 0, "msg": "success", "data": data}
                
                return data
            
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
            
            except (httpx.RequestError, httpx.TimeoutException) as e:
                logger.error(f"Request error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
            
            except Exception as e:
                logger.error(f"Unexpected error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
    
    async def get_funding_ohlc(
        self, 
        symbol: str = "BTC", 
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[FundingData]:
        """Get funding rate OHLC data."""
        endpoint = self.config["endpoints"]["funding_ohlc"]
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            response = await self._make_request(endpoint, params)
            data_list = response.get("data", [])
            
            result = []
            for item in data_list:
                try:
                    funding_data = FundingData(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        symbol=item["s"],
                        funding_rate=float(item["f"]),
                        mark_price=float(item["p"]),
                        index_price=float(item["i"]),
                        open_interest=float(item["o"]),
                    )
                    result.append(funding_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid funding data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} funding data points for {symbol}")
            return result
        
        except Exception as e:
            logger.error(f"Error fetching funding data: {e}")
            return []
    
    async def get_oi_ohlc(
        self, 
        symbol: str = "BTC", 
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[OIData]:
        """Get open interest OHLC data."""
        endpoint = self.config["endpoints"]["oi_ohlc"]
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            response = await self._make_request(endpoint, params)
            data_list = response.get("data", [])
            
            result = []
            for item in data_list:
                try:
                    oi_data = OIData(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        symbol=item["s"],
                        open_interest=float(item["o"]),
                        volume=float(item["v"]),
                        price=float(item["p"]),
                    )
                    result.append(oi_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid OI data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} OI data points for {symbol}")
            return result
        
        except Exception as e:
            logger.error(f"Error fetching OI data: {e}")
            return []
    
    async def get_liquidation_history(
        self, 
        symbol: str = "BTC", 
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[LiquidationData]:
        """Get liquidation history."""
        endpoint = self.config["endpoints"]["liquidation_history"]
        params = {
            "symbol": symbol,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            response = await self._make_request(endpoint, params)
            data_list = response.get("data", [])
            
            result = []
            for item in data_list:
                try:
                    liquidation_data = LiquidationData(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        symbol=item["s"],
                        side=item["side"],
                        quantity=float(item["q"]),
                        price=float(item["p"]),
                    )
                    result.append(liquidation_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid liquidation data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} liquidation data points for {symbol}")
            return result
        
        except Exception as e:
            logger.error(f"Error fetching liquidation data: {e}")
            return []
    
    async def get_long_short_ratio(
        self, 
        symbol: str = "BTC", 
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[LongShortData]:
        """Get long/short ratio data."""
        endpoint = self.config["endpoints"]["long_short_ratio"]
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            response = await self._make_request(endpoint, params)
            data_list = response.get("data", [])
            
            result = []
            for item in data_list:
                try:
                    long_short_data = LongShortData(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        symbol=item["s"],
                        long_short_ratio=float(item["r"]),
                        long_account_pct=float(item["la"]),
                        short_account_pct=float(item["sa"]),
                        long_position_pct=float(item["lp"]),
                        short_position_pct=float(item["sp"]),
                    )
                    result.append(long_short_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid long/short data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} long/short ratio data points for {symbol}")
            return result
        
        except Exception as e:
            logger.error(f"Error fetching long/short ratio data: {e}")
            return []
    
    async def get_taker_buy_sell(
        self, 
        symbol: str = "BTC", 
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[TakerFlowData]:
        """Get taker buy/sell flow data."""
        endpoint = self.config["endpoints"]["taker_buy_sell"]
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            response = await self._make_request(endpoint, params)
            data_list = response.get("data", [])
            
            result = []
            for item in data_list:
                try:
                    taker_flow_data = TakerFlowData(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        symbol=item["s"],
                        buy_volume=float(item["bv"]),
                        sell_volume=float(item["sv"]),
                        buy_sell_ratio=float(item["r"]),
                    )
                    result.append(taker_flow_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid taker flow data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} taker flow data points for {symbol}")
            return result
        
        except Exception as e:
            logger.error(f"Error fetching taker flow data: {e}")
            return []
    
    async def get_all_data(
        self, 
        symbol: str = "BTC", 
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, List[Any]]:
        """Get all available data for a symbol and time range."""
        logger.info(f"Fetching all data for {symbol} from {start_time} to {end_time}")
        
        return {
            "funding": await self.get_funding_ohlc(symbol, interval, limit, start_time, end_time),
            "oi": await self.get_oi_ohlc(symbol, interval, limit, start_time, end_time),
            "liquidations": await self.get_liquidation_history(symbol, limit, start_time, end_time),
            "long_short": await self.get_long_short_ratio(symbol, interval, limit, start_time, end_time),
            "taker_flow": await self.get_taker_buy_sell(symbol, interval, limit, start_time, end_time),
        }
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()
        logger.info("Closed CoinGlass client")
