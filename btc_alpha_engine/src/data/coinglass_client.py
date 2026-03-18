"""CoinGlass API client for derivatives data."""
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import httpx
from pydantic import BaseModel, Field

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import FundingData, OIData, LiquidationData, LongShortData, TakerFlowData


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
    
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                response = httpx.get(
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
                time.sleep(self.retry_backoff * (2 ** attempt))
            
            except (httpx.RequestError, httpx.TimeoutException) as e:
                logger.error(f"Request error: {str(e)}")
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
    
    def get_funding_ohlc(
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
        
        data = self._make_request(endpoint, params)
        data_list = data.get("data", [])
        
        result = []
        for item in data_list:
            try:
                funding_data = FundingData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=item["s"],
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"]),
                    funding_rate=float(item["fundingRate"]),
                    mark_price=float(item["markPrice"]),
                    index_price=float(item["indexPrice"]),
                    open_interest=float(item["openInterest"]) if "openInterest" in item else 0.0
                )
                result.append(funding_data)
            except (KeyError, ValueError) as e:
                logger.warning(f"Skipping invalid funding data: {item}, error: {e}")
        
        return result
    
    def get_oi_ohlc(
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
        
        data = self._make_request(endpoint, params)
        data_list = data.get("data", [])
        
        result = []
        for item in data_list:
            try:
                oi_data = OIData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=item["s"],
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"]),
                    open_interest=float(item["openInterest"]),
                    price=float(item["price"])
                )
                result.append(oi_data)
            except (KeyError, ValueError) as e:
                logger.warning(f"Skipping invalid OI data: {item}, error: {e}")
        
        return result
    
    def get_liquidation_history(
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
        
        data = self._make_request(endpoint, params)
        data_list = data.get("data", [])
        
        result = []
        for item in data_list:
            try:
                liquidation_data = LiquidationData(
                    timestamp=datetime.fromtimestamp(item["timestamp"] / 1000),
                    symbol=item["symbol"],
                    side=item["side"],
                    quantity=float(item["liquidationQty"]),
                    price=float(item["price"]),
                )
                result.append(liquidation_data)
            except (KeyError, ValueError) as e:
                logger.warning(f"Skipping invalid liquidation data: {item}, error: {e}")
        
        return result
    
    def get_long_short_ratio(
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
        
        data = self._make_request(endpoint, params)
        data_list = data.get("data", [])
        
        result = []
        for item in data_list:
            try:
                long_short_data = LongShortData(
                    timestamp=datetime.fromtimestamp(item["timestamp"] / 1000),
                    symbol=item["symbol"],
                    long_short_ratio=float(item["longShortRatio"]),
                    long_account_pct=float(item["longAccount"]),
                    short_account_pct=float(item["shortAccount"]),
                    long_position_pct=float(item["longPosition"]),
                    short_position_pct=float(item["shortPosition"]),
                )
                result.append(long_short_data)
            except (KeyError, ValueError) as e:
                logger.warning(f"Skipping invalid long/short data: {item}, error: {e}")
        
        return result
    
    def get_taker_buy_sell(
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
        
        data = self._make_request(endpoint, params)
        data_list = data.get("data", [])
        
        result = []
        for item in data_list:
            try:
                taker_flow_data = TakerFlowData(
                    timestamp=datetime.fromtimestamp(item["timestamp"] / 1000),
                    symbol=item["symbol"],
                    buy_volume=float(item["buyVol"]),
                    sell_volume=float(item["sellVol"]),
                    buy_sell_ratio=float(item["ratio"]),
                )
                result.append(taker_flow_data)
            except (KeyError, ValueError) as e:
                logger.warning(f"Skipping invalid taker flow data: {item}, error: {e}")
        
        return result
    
    async def close(self):
        """Placeholder for async close."""
        pass
