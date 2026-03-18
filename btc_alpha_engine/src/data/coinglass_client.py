"""CoinGlass API client for derivatives data."""
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

import httpx
import pandas as pd
from pydantic import BaseModel, Field

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger

logger = get_logger(__name__)


class CoinGlassFunding(BaseModel):
    """CoinGlass funding rate data."""
    timestamp: datetime
    symbol: str
    funding_rate: float
    mark_price: float
    index_price: float
    open_interest: float


class CoinGlassOI(BaseModel):
    """CoinGlass open interest data."""
    timestamp: datetime
    symbol: str
    open_interest: float
    volume: float
    price: float


class CoinGlassLiquidation(BaseModel):
    """CoinGlass liquidation data."""
    timestamp: datetime
    symbol: str
    side: str  # long/short
    quantity: float
    price: float


class CoinGlassLongShort(BaseModel):
    """CoinGlass long/short ratio data."""
    timestamp: datetime
    symbol: str
    long_short_ratio: float
    long_account_pct: float
    short_account_pct: float
    long_position_pct: float
    short_position_pct: float


class CoinGlassTakerFlow(BaseModel):
    """CoinGlass taker buy/sell flow data."""
    timestamp: datetime
    symbol: str
    buy_volume: float
    sell_volume: float
    buy_sell_ratio: float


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
                logger.error(f"HTTP error: {e.response.status_code} - {e.response.text}",
                           endpoint=endpoint, attempt=attempt)
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
            
            except (httpx.RequestError, httpx.TimeoutException) as e:
                logger.error(f"Request error: {str(e)}", endpoint=endpoint, attempt=attempt)
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
    
    def get_funding_rates(self, symbol: str = "BTC", interval: str = "1h", 
                          start_time: Optional[datetime] = None,
                          end_time: Optional[datetime] = None) -> List[CoinGlassFunding]:
        """Get historical funding rates."""
        params = {
            "symbol": symbol,
            "interval": interval
        }
        
        if start_time:
            params["start_time"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["end_time"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request("funding_rate/history", params)
        
        funding_rates = []
        for item in data.get("data", []):
            funding_rates.append(CoinGlassFunding(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item["s"],
                funding_rate=float(item["f"]),
                mark_price=float(item["m"]),
                index_price=float(item["i"]),
                open_interest=float(item["o"])
            ))
        
        return funding_rates
    
    def get_open_interest(self, symbol: str = "BTC", interval: str = "1h",
                         start_time: Optional[datetime] = None,
                         end_time: Optional[datetime] = None) -> List[CoinGlassOI]:
        """Get historical open interest."""
        params = {
            "symbol": symbol,
            "interval": interval
        }
        
        if start_time:
            params["start_time"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["end_time"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request("open_interest/history", params)
        
        oi_data = []
        for item in data.get("data", []):
            oi_data.append(CoinGlassOI(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item["s"],
                open_interest=float(item["o"]),
                volume=float(item["v"]),
                price=float(item["p"])
            ))
        
        return oi_data
    
    def get_liquidations(self, symbol: str = "BTC", interval: str = "1h",
                        start_time: Optional[datetime] = None,
                        end_time: Optional[datetime] = None) -> List[CoinGlassLiquidation]:
        """Get historical liquidation data."""
        params = {
            "symbol": symbol,
            "interval": interval
        }
        
        if start_time:
            params["start_time"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["end_time"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request("liquidation/history", params)
        
        liquidations = []
        for item in data.get("data", []):
            liquidations.append(CoinGlassLiquidation(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item["s"],
                side=item["side"],
                quantity=float(item["q"]),
                price=float(item["p"])
            ))
        
        return liquidations
    
    def get_long_short_ratio(self, symbol: str = "BTC", interval: str = "1h",
                           start_time: Optional[datetime] = None,
                           end_time: Optional[datetime] = None) -> List[CoinGlassLongShort]:
        """Get long/short ratio data."""
        params = {
            "symbol": symbol,
            "interval": interval
        }
        
        if start_time:
            params["start_time"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["end_time"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request("long_short_ratio/history", params)
        
        ratios = []
        for item in data.get("data", []):
            ratios.append(CoinGlassLongShort(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item["s"],
                long_short_ratio=float(item["r"]),
                long_account_pct=float(item["la"]),
                short_account_pct=float(item["sa"]),
                long_position_pct=float(item["lp"]),
                short_position_pct=float(item["sp"])
            ))
        
        return ratios
    
    def get_taker_flow(self, symbol: str = "BTC", interval: str = "1h",
                      start_time: Optional[datetime] = None,
                      end_time: Optional[datetime] = None) -> List[CoinGlassTakerFlow]:
        """Get taker buy/sell flow data."""
        params = {
            "symbol": symbol,
            "interval": interval
        }
        
        if start_time:
            params["start_time"] = int(start_time.timestamp() * 1000)
        if end_time:
            params["end_time"] = int(end_time.timestamp() * 1000)
        
        data = self._make_request("taker_flow/history", params)
        
        flows = []
        for item in data.get("data", []):
            flows.append(CoinGlassTakerFlow(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                symbol=item["s"],
                buy_volume=float(item["bv"]),
                sell_volume=float(item["sv"]),
                buy_sell_ratio=float(item["r"])
            ))
        
        return flows
    
    def get_latest_data(self, symbol: str = "BTC") -> Dict[str, Any]:
        """Get latest snapshot of all data types."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=1)
        
        return {
            "funding": self.get_funding_rates(symbol, "1h", start_time, end_time),
            "oi": self.get_open_interest(symbol, "1h", start_time, end_time),
            "liquidations": self.get_liquidations(symbol, "1h", start_time, end_time),
            "long_short": self.get_long_short_ratio(symbol, "1h", start_time, end_time),
            "taker_flow": self.get_taker_flow(symbol, "1h", start_time, end_time)
        }