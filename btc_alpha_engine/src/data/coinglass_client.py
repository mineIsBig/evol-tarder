"""CoinGlass API client for derivatives data."""
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import httpx
import pandas as pd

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
        self.last_request_time = 0.0
        
        self.headers = {
            "User-Agent": "BTC-Alpha-Engine/0.1.0",
            "Content-Type": "application/json",
        }
        if self.api_key:
            self.headers["coinglassSecret"] = self.api_key
    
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
    
    def _make_request(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}{endpoint}"
        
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
    
    def get_funding_ohlc(self, symbol: str = "BTC", interval: str = "h1",
                         start_time: Optional[datetime] = None,
                         end_time: Optional[datetime] = None,
                         limit: int = 1000) -> List[FundingData]:
        """Get historical funding rate OHLC data.
        
        Args:
            symbol: Trading symbol (e.g., "BTC")
            interval: Time interval (e.g., "h1", "h4", "h8")
            start_time: Start time for data
            end_time: End time for data
            limit: Maximum number of records to return
            
        Returns:
            List of FundingData objects
        """
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("/v2/futures/fundingRate/ohlc-history", params)
            
            funding_rates = []
            for item in data.get("data", []):
                funding_rates.append(FundingData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    funding_rate=float(item.get("c", 0)),
                    mark_price=float(item.get("m", 0)) if "m" in item else None,
                    index_price=float(item.get("i", 0)) if "i" in item else None,
                    open_interest=float(item.get("o", 0)) if "o" in item else None
                ))
            
            logger.info(f"Retrieved {len(funding_rates)} funding rate records")
            return funding_rates
        
        except Exception as e:
            logger.error(f"Failed to get funding data: {str(e)}")
            return []
    
    def get_oi_ohlc(self, symbol: str = "BTC", interval: str = "h1",
                    start_time: Optional[datetime] = None,
                    end_time: Optional[datetime] = None,
                    limit: int = 1000) -> List[OIData]:
        """Get historical open interest OHLC data.
        
        Args:
            symbol: Trading symbol (e.g., "BTC")
            interval: Time interval (e.g., "h1", "h4", "h8")
            start_time: Start time for data
            end_time: End time for data
            limit: Maximum number of records to return
            
        Returns:
            List of OIData objects
        """
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("/v2/futures/openInterest/ohlc-history", params)
            
            oi_data = []
            for item in data.get("data", []):
                oi_data.append(OIData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    open_interest=float(item.get("c", 0)),
                    volume=float(item.get("v", 0)) if "v" in item else None,
                    price=float(item.get("p", 0)) if "p" in item else None
                ))
            
            logger.info(f"Retrieved {len(oi_data)} open interest records")
            return oi_data
        
        except Exception as e:
            logger.error(f"Failed to get OI data: {str(e)}")
            return []
    
    def get_liquidation_history(self, symbol: str = "BTC", interval: str = "h1",
                                start_time: Optional[datetime] = None,
                                end_time: Optional[datetime] = None,
                                limit: int = 1000) -> List[LiquidationData]:
        """Get historical liquidation data.
        
        Args:
            symbol: Trading symbol (e.g., "BTC")
            interval: Time interval (e.g., "h1", "h4", "h8")
            start_time: Start time for data
            end_time: End time for data
            limit: Maximum number of records to return
            
        Returns:
            List of LiquidationData objects
        """
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("/v2/futures/liquidation/history", params)
            
            liquidations = []
            for item in data.get("data", []):
                # Parse long and short liquidations
                long_liq = float(item.get("l", 0))
                short_liq = float(item.get("s", 0))
                
                # Create liquidation records for both sides
                if long_liq > 0:
                    liquidations.append(LiquidationData(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        symbol=symbol,
                        side="long",
                        quantity=long_liq,
                        price=float(item.get("p", 0)) if "p" in item else 0
                    ))
                
                if short_liq > 0:
                    liquidations.append(LiquidationData(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        symbol=symbol,
                        side="short",
                        quantity=short_liq,
                        price=float(item.get("p", 0)) if "p" in item else 0
                    ))
            
            logger.info(f"Retrieved {len(liquidations)} liquidation records")
            return liquidations
        
        except Exception as e:
            logger.error(f"Failed to get liquidation data: {str(e)}")
            return []
    
    def get_long_short_ratio(self, symbol: str = "BTC", interval: str = "h1",
                             start_time: Optional[datetime] = None,
                             end_time: Optional[datetime] = None,
                             limit: int = 1000) -> List[LongShortData]:
        """Get long/short ratio data.
        
        Args:
            symbol: Trading symbol (e.g., "BTC")
            interval: Time interval (e.g., "h1", "h4", "h8")
            start_time: Start time for data
            end_time: End time for data
            limit: Maximum number of records to return
            
        Returns:
            List of LongShortData objects
        """
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("/v2/futures/longShort/accounts", params)
            
            ratios = []
            for item in data.get("data", []):
                long_pct = float(item.get("l", 50))
                short_pct = float(item.get("s", 50))
                
                ratios.append(LongShortData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    long_short_ratio=long_pct / short_pct if short_pct > 0 else 1.0,
                    long_account_pct=long_pct,
                    short_account_pct=short_pct,
                    long_position_pct=long_pct,
                    short_position_pct=short_pct
                ))
            
            logger.info(f"Retrieved {len(ratios)} long/short ratio records")
            return ratios
        
        except Exception as e:
            logger.error(f"Failed to get long/short ratio data: {str(e)}")
            return []
    
    def get_taker_buy_sell(self, symbol: str = "BTC", interval: str = "h1",
                           start_time: Optional[datetime] = None,
                           end_time: Optional[datetime] = None,
                           limit: int = 1000) -> List[TakerFlowData]:
        """Get taker buy/sell flow data.
        
        Args:
            symbol: Trading symbol (e.g., "BTC")
            interval: Time interval (e.g., "h1", "h4", "h8")
            start_time: Start time for data
            end_time: End time for data
            limit: Maximum number of records to return
            
        Returns:
            List of TakerFlowData objects
        """
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        try:
            data = self._make_request("/v2/futures/takerBuySell/ohlc-history", params)
            
            flows = []
            for item in data.get("data", []):
                buy_vol = float(item.get("b", 0))
                sell_vol = float(item.get("s", 0))
                total_vol = buy_vol + sell_vol
                
                flows.append(TakerFlowData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=symbol,
                    buy_volume=buy_vol,
                    sell_volume=sell_vol,
                    buy_sell_ratio=buy_vol / sell_vol if sell_vol > 0 else 1.0,
                    buy_notional=buy_vol * float(item.get("c", 0)) if "c" in item else None,
                    sell_notional=sell_vol * float(item.get("c", 0)) if "c" in item else None
                ))
            
            logger.info(f"Retrieved {len(flows)} taker flow records")
            return flows
        
        except Exception as e:
            logger.error(f"Failed to get taker flow data: {str(e)}")
            return []
    
    def get_latest_snapshot(self, symbol: str = "BTC") -> Dict[str, Any]:
        """Get latest snapshot of all data types.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Dictionary with latest data for each type
        """
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=24)
        
        return {
            "funding": self.get_funding_ohlc(symbol, "h1", start_time, end_time, limit=24),
            "oi": self.get_oi_ohlc(symbol, "h1", start_time, end_time, limit=24),
            "liquidations": self.get_liquidation_history(symbol, "h1", start_time, end_time, limit=24),
            "long_short": self.get_long_short_ratio(symbol, "h1", start_time, end_time, limit=24),
            "taker_flow": self.get_taker_buy_sell(symbol, "h1", start_time, end_time, limit=24)
        }
    
    def close(self) -> None:
        """Close the client and cleanup resources."""
        logger.info("CoinGlass client closed")