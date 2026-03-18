"""CoinGlass API client for derivatives data."""
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

import httpx
import pandas as pd

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import (
    FundingData, OpenInterestData, LiquidationData,
    LongShortData, TakerFlowData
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
        self.last_request_time = 0.0
        
        self.headers = {
            "User-Agent": "BTC-Alpha-Engine/0.1.0",
            "Content-Type": "application/json",
        }
        if self.api_key:
            self.headers["apikey"] = self.api_key
        
        self.client = httpx.Client(timeout=self.timeout)
    
    def _wait_for_rate_limit(self) -> None:
        """Wait if necessary to respect rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 60.0 / self.rate_limit
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(
        self, 
        endpoint: str, 
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                response = self.client.get(
                    url,
                    headers=self.headers,
                    params=params,
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
            
            except httpx.HTTPStatusError as e:
                logger.error(
                    f"HTTP error: {e.response.status_code} - {e.response.text}"
                )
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
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[FundingData]:
        """Get historical funding rate OHLC data.
        
        Args:
            symbol: Trading symbol (default: BTC)
            interval: Time interval (default: 1h)
            limit: Maximum number of records
            start_time: Start time for data
            end_time: End time for data
            
        Returns:
            List of FundingData objects
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request(
                self.config["endpoints"]["funding_ohlc"],
                params
            )
            
            funding_data = []
            for item in data.get("data", []):
                funding_data.append(FundingData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    funding_rate=float(item.get("c", 0)),  # Close as current rate
                    mark_price=float(item.get("m", 0)) if "m" in item else None,
                    index_price=float(item.get("i", 0)) if "i" in item else None,
                    open_interest=float(item.get("o", 0)) if "o" in item else None
                ))
            
            logger.info(f"Retrieved {len(funding_data)} funding records")
            return funding_data
            
        except Exception as e:
            logger.error(f"Failed to fetch funding data: {e}")
            return []
    
    def get_oi_ohlc(
        self,
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[OpenInterestData]:
        """Get historical open interest OHLC data.
        
        Args:
            symbol: Trading symbol
            interval: Time interval
            limit: Maximum records
            start_time: Start time
            end_time: End time
            
        Returns:
            List of OpenInterestData objects
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request(
                self.config["endpoints"]["oi_ohlc"],
                params
            )
            
            oi_data = []
            for item in data.get("data", []):
                oi_data.append(OpenInterestData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    open_interest=float(item.get("c", 0)),
                    volume=float(item.get("v", 0)) if "v" in item else None,
                    price=float(item.get("p", 0)) if "p" in item else None
                ))
            
            logger.info(f"Retrieved {len(oi_data)} OI records")
            return oi_data
            
        except Exception as e:
            logger.error(f"Failed to fetch OI data: {e}")
            return []
    
    def get_liquidation_history(
        self,
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[LiquidationData]:
        """Get historical liquidation data.
        
        Args:
            symbol: Trading symbol
            interval: Time interval
            limit: Maximum records
            start_time: Start time
            end_time: End time
            
        Returns:
            List of LiquidationData objects
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request(
                self.config["endpoints"]["liquidation_history"],
                params
            )
            
            liquidation_data = []
            for item in data.get("data", []):
                # Parse long and short liquidations
                long_qty = float(item.get("lq", 0))  # long quantity
                short_qty = float(item.get("sq", 0))  # short quantity
                price = float(item.get("p", 0))
                
                if long_qty > 0:
                    liquidation_data.append(LiquidationData(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        symbol=symbol,
                        side="long",
                        quantity=long_qty,
                        price=price,
                        usd_value=long_qty * price
                    ))
                
                if short_qty > 0:
                    liquidation_data.append(LiquidationData(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        symbol=symbol,
                        side="short",
                        quantity=short_qty,
                        price=price,
                        usd_value=short_qty * price
                    ))
            
            logger.info(f"Retrieved {len(liquidation_data)} liquidation records")
            return liquidation_data
            
        except Exception as e:
            logger.error(f"Failed to fetch liquidation data: {e}")
            return []
    
    def get_long_short_ratio(
        self,
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[LongShortData]:
        """Get long/short ratio data.
        
        Args:
            symbol: Trading symbol
            interval: Time interval
            limit: Maximum records
            start_time: Start time
            end_time: End time
            
        Returns:
            List of LongShortData objects
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request(
                self.config["endpoints"]["long_short_ratio"],
                params
            )
            
            ratio_data = []
            for item in data.get("data", []):
                ratio_data.append(LongShortData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    long_short_ratio=float(item.get("r", 1.0)),
                    long_account_pct=float(item.get("la", 50.0)),
                    short_account_pct=float(item.get("sa", 50.0)),
                    long_position_pct=float(item.get("lp", 50.0)),
                    short_position_pct=float(item.get("sp", 50.0))
                ))
            
            logger.info(f"Retrieved {len(ratio_data)} long/short ratio records")
            return ratio_data
            
        except Exception as e:
            logger.error(f"Failed to fetch long/short ratio data: {e}")
            return []
    
    def get_taker_buy_sell(
        self,
        symbol: str = "BTC",
        interval: str = "1h",
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[TakerFlowData]:
        """Get taker buy/sell flow data.
        
        Args:
            symbol: Trading symbol
            interval: Time interval
            limit: Maximum records
            start_time: Start time
            end_time: End time
            
        Returns:
            List of TakerFlowData objects
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request(
                self.config["endpoints"]["taker_buy_sell"],
                params
            )
            
            flow_data = []
            for item in data.get("data", []):
                buy_vol = float(item.get("bv", 0))
                sell_vol = float(item.get("sv", 0))
                total_vol = buy_vol + sell_vol
                
                flow_data.append(TakerFlowData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    buy_volume=buy_vol,
                    sell_volume=sell_vol,
                    buy_sell_ratio=buy_vol / sell_vol if sell_vol > 0 else 1.0,
                    buy_notional=float(item.get("bn", 0)) if "bn" in item else None,
                    sell_notional=float(item.get("sn", 0)) if "sn" in item else None
                ))
            
            logger.info(f"Retrieved {len(flow_data)} taker flow records")
            return flow_data
            
        except Exception as e:
            logger.error(f"Failed to fetch taker flow data: {e}")
            return []
    
    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
