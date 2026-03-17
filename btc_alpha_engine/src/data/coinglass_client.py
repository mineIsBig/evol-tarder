"""CoinGlass API client for derivatives data."""

import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel, Field, validator

from src.common.config import settings
from src.common.exceptions import APIError, RateLimitError
from src.common.logging_config import get_logger

logger = get_logger(__name__)


class CoinGlassFundingData(BaseModel):
    """CoinGlass funding rate data."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    predicted_rate: Optional[float] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class CoinGlassOpenInterestData(BaseModel):
    """CoinGlass open interest data."""
    timestamp: datetime
    symbol: str
    open_interest: float
    open_interest_usd: Optional[float] = None


class CoinGlassLiquidationsData(BaseModel):
    """CoinGlass liquidations data."""
    timestamp: datetime
    symbol: str
    long_liquidations: float
    short_liquidations: float
    total_liquidations: float


class CoinGlassLongShortData(BaseModel):
    """CoinGlass long/short ratio data."""
    timestamp: datetime
    symbol: str
    long_ratio: float
    short_ratio: float
    long_account_ratio: Optional[float] = None
    short_account_ratio: Optional[float] = None


class CoinGlassTakerFlowData(BaseModel):
    """CoinGlass taker buy/sell flow data."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float


class CoinGlassClient:
    """CoinGlass API client with retry logic and rate limiting."""
    
    BASE_URL = "https://api.coinglass.com/api/v1"
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize CoinGlass client.
        
        Args:
            api_key: CoinGlass API key. If None, uses settings from config.
        """
        self.api_key = api_key or settings.coinglass.api_key
        self.client = httpx.Client(
            base_url=self.BASE_URL,
            headers={"X-API-KEY": self.api_key} if self.api_key else {},
            timeout=30.0,
        )
        self._last_request_time: Optional[datetime] = None
        self._min_request_interval = 0.1  # 100ms between requests
        logger.info("CoinGlass client initialized")
    
    def _rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        if self._last_request_time is not None:
            elapsed = (datetime.utcnow() - self._last_request_time).total_seconds()
            if elapsed < self._min_request_interval:
                time.sleep(self._min_request_interval - elapsed)
        self._last_request_time = datetime.utcnow()
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        retries: int = 3,
    ) -> Dict[str, Any]:
        """Make API request with retry logic.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            params: Query parameters
            retries: Number of retry attempts
            
        Returns:
            JSON response data
            
        Raises:
            APIError: If request fails after retries
            RateLimitError: If rate limit is exceeded
        """
        for attempt in range(retries):
            try:
                self._rate_limit()
                
                response = self.client.request(method, endpoint, params=params)
                
                if response.status_code == 429:
                    raise RateLimitError("Rate limit exceeded")
                
                response.raise_for_status()
                return response.json()
                
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    raise RateLimitError("Rate limit exceeded")
                if attempt == retries - 1:
                    raise APIError(f"HTTP error: {e.response.status_code}") from e
                logger.warning(f"Request failed, retrying... ({attempt + 1}/{retries})")
                time.sleep(2 ** attempt)  # Exponential backoff
                
            except Exception as e:
                if attempt == retries - 1:
                    raise APIError(f"Request failed: {str(e)}") from e
                logger.warning(f"Request failed, retrying... ({attempt + 1}/{retries})")
                time.sleep(2 ** attempt)
        
        raise APIError("Max retries exceeded")
    
    def get_funding_ohlc(
        self,
        symbol: str = "BTC",
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        interval: str = "1h",
    ) -> List[CoinGlassFundingData]:
        """Get funding rate OHLC data.
        
        Args:
            symbol: Trading pair symbol (e.g., "BTC")
            start_time: Start time for data
            end_time: End time for data
            interval: Time interval (1h, 4h, 8h, etc.)
            
        Returns:
            List of funding rate data points
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("GET", "/futures/fundingRate/ohlc", params)
            
            results = []
            for item in data.get("data", []):
                results.append(CoinGlassFundingData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    funding_rate=item.get("o", 0),
                    predicted_rate=item.get("c"),
                ))
            
            logger.info(f"Retrieved {len(results)} funding rate records for {symbol}")
            return results
            
        except Exception as e:
            logger.error(f"Failed to get funding data: {e}")
            raise
    
    def get_open_interest_ohlc(
        self,
        symbol: str = "BTC",
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        interval: str = "1h",
    ) -> List[CoinGlassOpenInterestData]:
        """Get open interest OHLC data.
        
        Args:
            symbol: Trading pair symbol
            start_time: Start time for data
            end_time: End time for data
            interval: Time interval
            
        Returns:
            List of open interest data points
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("GET", "/futures/openInterest/ohlc", params)
            
            results = []
            for item in data.get("data", []):
                results.append(CoinGlassOpenInterestData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    open_interest=item.get("o", 0),
                    open_interest_usd=item.get("c"),
                ))
            
            logger.info(f"Retrieved {len(results)} OI records for {symbol}")
            return results
            
        except Exception as e:
            logger.error(f"Failed to get OI data: {e}")
            raise
    
    def get_liquidation_history(
        self,
        symbol: str = "BTC",
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        interval: str = "1h",
    ) -> List[CoinGlassLiquidationsData]:
        """Get liquidation history data.
        
        Args:
            symbol: Trading pair symbol
            start_time: Start time for data
            end_time: End time for data
            interval: Time interval
            
        Returns:
            List of liquidation data points
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("GET", "/futures/liquidation/history", params)
            
            results = []
            for item in data.get("data", []):
                long_liq = item.get("longLiquidation", 0)
                short_liq = item.get("shortLiquidation", 0)
                results.append(CoinGlassLiquidationsData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    long_liquidations=long_liq,
                    short_liquidations=short_liq,
                    total_liquidations=long_liq + short_liq,
                ))
            
            logger.info(f"Retrieved {len(results)} liquidation records for {symbol}")
            return results
            
        except Exception as e:
            logger.error(f"Failed to get liquidation data: {e}")
            raise
    
    def get_long_short_ratio(
        self,
        symbol: str = "BTC",
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        interval: str = "1h",
    ) -> List[CoinGlassLongShortData]:
        """Get long/short ratio data.
        
        Args:
            symbol: Trading pair symbol
            start_time: Start time for data
            end_time: End time for data
            interval: Time interval
            
        Returns:
            List of long/short ratio data points
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("GET", "/futures/longShortRatio/ohlc", params)
            
            results = []
            for item in data.get("data", []):
                results.append(CoinGlassLongShortData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    long_ratio=item.get("longRatio", 0.5),
                    short_ratio=item.get("shortRatio", 0.5),
                    long_account_ratio=item.get("longAccountRatio"),
                    short_account_ratio=item.get("shortAccountRatio"),
                ))
            
            logger.info(f"Retrieved {len(results)} long/short records for {symbol}")
            return results
            
        except Exception as e:
            logger.error(f"Failed to get long/short data: {e}")
            raise
    
    def get_taker_flow(
        self,
        symbol: str = "BTC",
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        interval: str = "1h",
    ) -> List[CoinGlassTakerFlowData]:
        """Get taker buy/sell flow data.
        
        Args:
            symbol: Trading pair symbol
            start_time: Start time for data
            end_time: End time for data
            interval: Time interval
            
        Returns:
            List of taker flow data points
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("GET", "/futures/takerBuySellVolume/ohlc", params)
            
            results = []
            for item in data.get("data", []):
                buy_vol = item.get("buyVolume", 0)
                sell_vol = item.get("sellVolume", 0)
                ratio = buy_vol / (sell_vol + 1e-10)  # Avoid division by zero
                results.append(CoinGlassTakerFlowData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    buy_volume=buy_vol,
                    sell_volume=sell_vol,
                    buy_sell_ratio=ratio,
                ))
            
            logger.info(f"Retrieved {len(results)} taker flow records for {symbol}")
            return results
            
        except Exception as e:
            logger.error(f"Failed to get taker flow data: {e}")
            raise
    
    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()
        logger.info("CoinGlass client closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()