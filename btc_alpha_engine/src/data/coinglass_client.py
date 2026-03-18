"""CoinGlass API client for derivatives data with rate limiting and retry logic."""
import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import httpx
import pandas as pd
from pydantic import BaseModel, Field

from src.common.config import get_settings, load_yaml_config
from src.common.logging import get_logger
from src.common.types import (
    FundingData, OIData, LiquidationData, 
    LongShortData, TakerFlowData
)


logger = get_logger(__name__)


class CoinGlassResponse(BaseModel):
    """Base model for CoinGlass API responses."""
    code: int = Field(default=0, description="Response code")
    msg: str = Field(default="", description="Response message")
    data: Optional[List[Dict[str, Any]]] = Field(default=None, description="Response data")


class CoinGlassClient:
    """CoinGlass API client with rate limiting and retry logic."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_yaml_config("data_sources")
        self.coinglass_config = self.config["coinglass"]
        self.base_url = self.coinglass_config["base_url"]
        self.api_key = self.settings.coinglass_api_key
        self.rate_limit = self.coinglass_config["rate_limit"]
        self.timeout = self.coinglass_config["timeout"]
        self.retry_attempts = self.coinglass_config["retry_attempts"]
        self.retry_backoff = self.coinglass_config["retry_backoff"]
        self.endpoints = self.coinglass_config["endpoints"]
        self.last_request_time = 0.0
        
        # Validate API key
        if not self.api_key:
            logger.warning("CoinGlass API key not set. Some endpoints may be unavailable.")
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={
                "accept": "application/json",
                "content-type": "application/json",
                "apikey": self.api_key or ""
            }
        )
    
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
                    logger.warning(f"Unexpected response format: {type(data)}")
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
        endpoint = self.endpoints["funding_ohlc"]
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
                        symbol=item.get("s", symbol),
                        funding_rate=float(item.get("f", 0)),
                        mark_price=float(item.get("p", 0)),
                        index_price=float(item.get("i", 0)),
                        open_interest=float(item.get("o", 0)),
                    )
                    result.append(funding_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid funding data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} funding data points")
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
        endpoint = self.endpoints["oi_ohlc"]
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
                        symbol=item.get("s", symbol),
                        open_interest=float(item.get("o", 0)),
                        volume=float(item.get("v", 0)),
                        price=float(item.get("p", 0)),
                    )
                    result.append(oi_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid OI data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} OI data points")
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
        endpoint = self.endpoints["liquidation_history"]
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
                        symbol=item.get("s", symbol),
                        side=str(item.get("side", "unknown")),
                        quantity=float(item.get("q", 0)),
                        price=float(item.get("p", 0)),
                    )
                    result.append(liquidation_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid liquidation data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} liquidation data points")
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
        endpoint = self.endpoints["long_short_ratio"]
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
                        symbol=item.get("s", symbol),
                        long_short_ratio=float(item.get("r", 0)),
                        long_account_pct=float(item.get("la", 0)),
                        short_account_pct=float(item.get("sa", 0)),
                        long_position_pct=float(item.get("lp", 0)),
                        short_position_pct=float(item.get("sp", 0)),
                    )
                    result.append(long_short_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid long/short data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} long/short ratio data points")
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
        endpoint = self.endpoints["taker_buy_sell"]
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
                        symbol=item.get("s", symbol),
                        buy_volume=float(item.get("bv", 0)),
                        sell_volume=float(item.get("sv", 0)),
                        buy_sell_ratio=float(item.get("r", 0)),
                    )
                    result.append(taker_flow_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid taker flow data: {item}, error: {e}")
            
            logger.info(f"Fetched {len(result)} taker flow data points")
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
    ) -> Dict[str, List]:
        """Get all available data for a symbol and time range."""
        logger.info(f"Fetching all CoinGlass data for {symbol} from {start_time} to {end_time}")
        
        try:
            # Fetch all data types concurrently
            tasks = [
                self.get_funding_ohlc(symbol, interval, limit, start_time, end_time),
                self.get_oi_ohlc(symbol, interval, limit, start_time, end_time),
                self.get_liquidation_history(symbol, limit, start_time, end_time),
                self.get_long_short_ratio(symbol, interval, limit, start_time, end_time),
                self.get_taker_buy_sell(symbol, interval, limit, start_time, end_time),
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Handle exceptions
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Error fetching data type {i}: {result}")
                    results[i] = []
            
            return {
                "funding": results[0],
                "oi": results[1],
                "liquidations": results[2],
                "long_short": results[3],
                "taker_flow": results[4],
            }
        
        except Exception as e:
            logger.error(f"Error fetching all CoinGlass data: {e}")
            return {
                "funding": [],
                "oi": [],
                "liquidations": [],
                "long_short": [],
                "taker_flow": [],
            }
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()
