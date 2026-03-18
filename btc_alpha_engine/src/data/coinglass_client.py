"""CoinGlass API client for derivatives data."""
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import FundingData, OIData, LiquidationData, LongShortData, TakerFlowData

logger = get_logger(__name__)


class CoinGlassClient:
    """Client for CoinGlass API with rate limiting and retry logic."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["coinglass"]
        self.base_url = self.config["base_url"]
        self.api_key = self.settings.coinglass_api_key
        self.rate_limit = self.config["rate_limit"]
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0.0
        
        # Setup headers
        self.headers = {
            "User-Agent": "BTC-Alpha-Engine/0.1.0",
            "Content-Type": "application/json",
        }
        if self.api_key:
            self.headers["coinglassSecret"] = self.api_key
        
        # Initialize HTTP client
        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
            headers=self.headers,
        )
        
        logger.info("CoinGlass client initialized", 
                   base_url=self.base_url, 
                   rate_limit=self.rate_limit)
    
    def _rate_limit(self) -> None:
        """Apply rate limiting to respect API limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 60.0 / self.rate_limit
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug("Rate limiting", sleep_time=sleep_time)
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(
        self, 
        endpoint: str, 
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            
        Returns:
            JSON response as dictionary
            
        Raises:
            httpx.HTTPStatusError: If request fails after retries
        """
        self._rate_limit()
        
        for attempt in range(self.retry_attempts):
            try:
                response = self.client.get(endpoint, params=params)
                response.raise_for_status()
                data = response.json()
                
                # Handle CoinGlass response format
                if isinstance(data, dict) and "data" in data:
                    return data
                return {"data": data}
                
            except httpx.HTTPStatusError as e:
                logger.error(
                    "HTTP error", 
                    attempt=attempt + 1,
                    status_code=e.response.status_code,
                    endpoint=endpoint
                )
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
                
            except Exception as e:
                logger.error(
                    "Request error", 
                    attempt=attempt + 1,
                    error=str(e),
                    endpoint=endpoint
                )
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
        
        return {}
    
    def get_funding_ohlc(
        self,
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[FundingData]:
        """Get funding rate OHLC data.
        
        Args:
            symbol: Trading symbol (e.g., "BTC")
            interval: Time interval (e.g., "1h", "4h")
            limit: Maximum number of records
            start_time: Start time for historical data
            end_time: End time for historical data
            
        Returns:
            List of FundingData objects
        """
        endpoint = self.config["endpoints"]["funding_ohlc"]
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        logger.info("Fetching funding OHLC", symbol=symbol, interval=interval, limit=limit)
        
        response = self._make_request(endpoint, params)
        data_list = response.get("data", [])
        
        results = []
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
                results.append(funding_data)
            except (KeyError, ValueError, TypeError) as e:
                logger.warning("Skipping invalid funding data", item=item, error=str(e))
                continue
        
        logger.info("Fetched funding data", count=len(results))
        return results
    
    def get_oi_ohlc(
        self,
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[OIData]:
        """Get open interest OHLC data.
        
        Args:
            symbol: Trading symbol
            interval: Time interval
            limit: Maximum number of records
            start_time: Start time
            end_time: End time
            
        Returns:
            List of OIData objects
        """
        endpoint = self.config["endpoints"]["oi_ohlc"]
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        logger.info("Fetching OI OHLC", symbol=symbol, interval=interval, limit=limit)
        
        response = self._make_request(endpoint, params)
        data_list = response.get("data", [])
        
        results = []
        for item in data_list:
            try:
                oi_data = OIData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=item.get("s", symbol),
                    open_interest=float(item.get("o", 0)),
                    volume=float(item.get("v", 0)),
                    price=float(item.get("p", 0)),
                )
                results.append(oi_data)
            except (KeyError, ValueError, TypeError) as e:
                logger.warning("Skipping invalid OI data", item=item, error=str(e))
                continue
        
        logger.info("Fetched OI data", count=len(results))
        return results
    
    def get_liquidation_history(
        self,
        symbol: str = "BTC",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[LiquidationData]:
        """Get liquidation history.
        
        Args:
            symbol: Trading symbol
            limit: Maximum number of records
            start_time: Start time
            end_time: End time
            
        Returns:
            List of LiquidationData objects
        """
        endpoint = self.config["endpoints"]["liquidation_history"]
        params: Dict[str, Any] = {
            "symbol": symbol,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        logger.info("Fetching liquidation history", symbol=symbol, limit=limit)
        
        response = self._make_request(endpoint, params)
        data_list = response.get("data", [])
        
        results = []
        for item in data_list:
            try:
                liquidation_data = LiquidationData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=item.get("s", symbol),
                    side=item.get("side", "unknown"),
                    quantity=float(item.get("q", 0)),
                    price=float(item.get("p", 0)),
                )
                results.append(liquidation_data)
            except (KeyError, ValueError, TypeError) as e:
                logger.warning("Skipping invalid liquidation data", item=item, error=str(e))
                continue
        
        logger.info("Fetched liquidation data", count=len(results))
        return results
    
    def get_long_short_ratio(
        self,
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[LongShortData]:
        """Get long/short ratio data.
        
        Args:
            symbol: Trading symbol
            interval: Time interval
            limit: Maximum number of records
            start_time: Start time
            end_time: End time
            
        Returns:
            List of LongShortData objects
        """
        endpoint = self.config["endpoints"]["long_short_ratio"]
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        logger.info("Fetching long/short ratio", symbol=symbol, interval=interval, limit=limit)
        
        response = self._make_request(endpoint, params)
        data_list = response.get("data", [])
        
        results = []
        for item in data_list:
            try:
                long_short_data = LongShortData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=item.get("s", symbol),
                    long_short_ratio=float(item.get("r", 1.0)),
                    long_account_pct=float(item.get("la", 50.0)),
                    short_account_pct=float(item.get("sa", 50.0)),
                    long_position_pct=float(item.get("lp", 50.0)),
                    short_position_pct=float(item.get("sp", 50.0)),
                )
                results.append(long_short_data)
            except (KeyError, ValueError, TypeError) as e:
                logger.warning("Skipping invalid long/short data", item=item, error=str(e))
                continue
        
        logger.info("Fetched long/short data", count=len(results))
        return results
    
    def get_taker_buy_sell(
        self,
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[TakerFlowData]:
        """Get taker buy/sell flow data.
        
        Args:
            symbol: Trading symbol
            interval: Time interval
            limit: Maximum number of records
            start_time: Start time
            end_time: End time
            
        Returns:
            List of TakerFlowData objects
        """
        endpoint = self.config["endpoints"]["taker_buy_sell"]
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        logger.info("Fetching taker flow", symbol=symbol, interval=interval, limit=limit)
        
        response = self._make_request(endpoint, params)
        data_list = response.get("data", [])
        
        results = []
        for item in data_list:
            try:
                taker_flow_data = TakerFlowData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=item.get("s", symbol),
                    buy_volume=float(item.get("bv", 0)),
                    sell_volume=float(item.get("sv", 0)),
                    buy_sell_ratio=float(item.get("r", 0.5)),
                )
                results.append(taker_flow_data)
            except (KeyError, ValueError, TypeError) as e:
                logger.warning("Skipping invalid taker flow data", item=item, error=str(e))
                continue
        
        logger.info("Fetched taker flow data", count=len(results))
        return results
    
    def get_all_data(
        self,
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 1000,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Dict[str, List[Any]]:
        """Get all available data types in one call.
        
        Args:
            symbol: Trading symbol
            interval: Time interval
            limit: Maximum number of records
            start_time: Start time
            end_time: End time
            
        Returns:
            Dictionary with all data types
        """
        logger.info("Fetching all CoinGlass data", symbol=symbol)
        
        return {
            "funding": self.get_funding_ohlc(symbol, interval, limit, start_time, end_time),
            "oi": self.get_oi_ohlc(symbol, interval, limit, start_time, end_time),
            "liquidations": self.get_liquidation_history(symbol, limit, start_time, end_time),
            "long_short": self.get_long_short_ratio(symbol, interval, limit, start_time, end_time),
            "taker_flow": self.get_taker_buy_sell(symbol, interval, limit, start_time, end_time),
        }
    
    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()
        logger.info("CoinGlass client closed")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()