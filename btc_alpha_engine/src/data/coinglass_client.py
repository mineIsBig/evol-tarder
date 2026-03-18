"""CoinGlass API client for derivatives data."""
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import httpx
import pandas as pd
from pydantic import BaseModel, Field

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import (
    MarketData, FundingData, OpenInterestData, LiquidationData,
    LongShortRatioData, TakerFlowData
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
    
    def get_funding_ohlc(self, symbol: str = "BTC", interval: str = "1h", 
                         limit: int = 1000) -> List[Dict[str, Any]]:
        """Get funding rate OHLC data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = self._make_request("funding_rate/history", params)
        return data.get("data", [])
    
    def get_oi_ohlc(self, symbol: str = "BTC", interval: str = "1h",
                    limit: int = 1000) -> List[Dict[str, Any]]:
        """Get open interest OHLC data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = self._make_request("open_interest/history", params)
        return data.get("data", [])
    
    def get_liquidation_history(self, symbol: str = "BTC", interval: str = "1h",
                               limit: int = 1000) -> List[Dict[str, Any]]:
        """Get liquidation history data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = self._make_request("liquidation/history", params)
        return data.get("data", [])
    
    def get_long_short_ratio(self, symbol: str = "BTC", interval: str = "1h",
                            limit: int = 1000) -> List[Dict[str, Any]]:
        """Get long/short ratio data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = self._make_request("long_short_ratio/history", params)
        return data.get("data", [])
    
    def get_taker_buy_sell(self, symbol: str = "BTC", interval: str = "1h",
                          limit: int = 1000) -> List[Dict[str, Any]]:
        """Get taker buy/sell flow data."""
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        data = self._make_request("taker_flow/history", params)
        return data.get("data", [])
    
    async def close(self):
        """Close any connections (placeholder for async support)."""
        pass


if __name__ == "__main__":
    # Test the client
    client = CoinGlassClient()
    print(f"Client initialized with base_url: {client.base_url}")
    print(f"API Key configured: {bool(client.api_key)}")