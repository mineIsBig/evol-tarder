"""CoinGlass API client for derivatives data."""
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import FundingData, OpenInterestData, LiquidationData, LongShortRatioData, TakerFlowData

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
    
    def get_funding_rates(self, symbol: str = "BTC", interval: str = "h1", 
                          start_time: Optional[datetime] = None,
                          end_time: Optional[datetime] = None,
                          limit: int = 100) -> List[FundingData]:
        """Get historical funding rates OHLC.
        
        Args:
            symbol: Trading pair symbol (e.g., "BTC")
            interval: Time interval (h1, h4, h8, d1)
            start_time: Start time for data
            end_time: End time for data
            limit: Maximum number of records to return
        
        Returns:
            List of FundingData objects
        """
        endpoint = f"futures/fundingRate/ohlc-history"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": min(limit, 500)
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request(endpoint, params)
        
        funding_rates = []
        for item in data.get("data", []):
            funding_rates.append(FundingData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item.get("s", symbol),
                funding_rate=float(item.get("c", 0)),
                mark_price=float(item.get("m", 0)) if "m" in item else None,
                index_price=float(item.get("i", 0)) if "i" in item else None,
                open_interest=float(item.get("o", 0)) if "o" in item else None
            ))
        
        return funding_rates
    
    def get_open_interest(self, symbol: str = "BTC", interval: str = "h1",
                         start_time: Optional[datetime] = None,
                         end_time: Optional[datetime] = None,
                         limit: int = 100) -> List[OpenInterestData]:
        """Get historical open interest OHLC.
        
        Args:
            symbol: Trading pair symbol
            interval: Time interval
            start_time: Start time
            end_time: End time
            limit: Maximum records
        
        Returns:
            List of OpenInterestData objects
        """
        endpoint = f"futures/openInterest/ohlc-history"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": min(limit, 500)
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request(endpoint, params)
        
        oi_data = []
        for item in data.get("data", []):
            oi_data.append(OpenInterestData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item.get("s", symbol),
                open_interest=float(item.get("c", 0)),
                volume=float(item.get("v", 0)) if "v" in item else None,
                price=float(item.get("p", 0)) if "p" in item else None
            ))
        
        return oi_data
    
    def get_liquidations(self, symbol: str = "BTC", interval: str = "h1",
                        start_time: Optional[datetime] = None,
                        end_time: Optional[datetime] = None,
                        limit: int = 100) -> List[LiquidationData]:
        """Get historical liquidation data.
        
        Args:
            symbol: Trading pair symbol
            interval: Time interval
            start_time: Start time
            end_time: End time
            limit: Maximum records
        
        Returns:
            List of LiquidationData objects
        """
        endpoint = f"futures/liquidation/v2/history"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": min(limit, 500)
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request(endpoint, params)
        
        liquidations = []
        for item in data.get("data", []):
            liquidations.append(LiquidationData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item.get("s", symbol),
                side="long" if item.get("l", 0) > 0 else "short",
                quantity=float(item.get("l", 0)) + float(item.get("s", 0)),
                price=float(item.get("p", 0)) if "p" in item else 0,
                usd_value=float(item.get("v", 0)) if "v" in item else None
            ))
        
        return liquidations
    
    def get_long_short_ratio(self, symbol: str = "BTC", interval: str = "h1",
                           start_time: Optional[datetime] = None,
                           end_time: Optional[datetime] = None,
                           limit: int = 100) -> List[LongShortRatioData]:
        """Get long/short ratio data.
        
        Args:
            symbol: Trading pair symbol
            interval: Time interval
            start_time: Start time
            end_time: End time
            limit: Maximum records
        
        Returns:
            List of LongShortRatioData objects
        """
        endpoint = f"futures/globalLongShortAccountRatio/history"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": min(limit, 500)
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request(endpoint, params)
        
        ratios = []
        for item in data.get("data", []):
            ratios.append(LongShortRatioData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item.get("s", symbol),
                long_short_ratio=float(item.get("r", 1.0)),
                long_account_pct=float(item.get("la", 50.0)),
                short_account_pct=float(item.get("sa", 50.0)),
                long_position_pct=float(item.get("lp", 50.0)),
                short_position_pct=float(item.get("sp", 50.0))
            ))
        
        return ratios
    
    def get_taker_flow(self, symbol: str = "BTC", interval: str = "h1",
                      start_time: Optional[datetime] = None,
                      end_time: Optional[datetime] = None,
                      limit: int = 100) -> List[TakerFlowData]:
        """Get taker buy/sell flow data.
        
        Args:
            symbol: Trading pair symbol
            interval: Time interval
            start_time: Start time
            end_time: End time
            limit: Maximum records
        
        Returns:
            List of TakerFlowData objects
        """
        endpoint = f"futures/takerBuySellVolume/history"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": min(limit, 500)
        }
        
        if start_time:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["endTime"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request(endpoint, params)
        
        flows = []
        for item in data.get("data", []):
            buy_vol = float(item.get("b", 0))
            sell_vol = float(item.get("s", 0))
            total_vol = buy_vol + sell_vol
            ratio = buy_vol / total_vol if total_vol > 0 else 0.5
            
            flows.append(TakerFlowData(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item.get("s", symbol),
                buy_volume=buy_vol,
                sell_volume=sell_vol,
                buy_sell_ratio=ratio,
                buy_notional=float(item.get("bn", 0)) if "bn" in item else None,
                sell_notional=float(item.get("sn", 0)) if "sn" in item else None
            ))
        
        return flows
    
    def get_latest_data(self, symbol: str = "BTC") -> Dict[str, Any]:
        """Get latest snapshot of all data types."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        return {
            "funding": self.get_funding_rates(symbol, "h1", start_time, end_time),
            "oi": self.get_open_interest(symbol, "h1", start_time, end_time),
            "liquidations": self.get_liquidations(symbol, "h1", start_time, end_time),
            "long_short": self.get_long_short_ratio(symbol, "h1", start_time, end_time),
            "taker_flow": self.get_taker_flow(symbol, "h1", start_time, end_time)
        }
    
    def close(self):
        """Close the client (no-op for sync client)."""
        pass
