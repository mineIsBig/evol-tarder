"""Hyperliquid API client for market data and trading."""
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx
from pydantic import BaseModel

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import Side, OrderType, OrderStatus

logger = get_logger(__name__)


class HyperliquidCandle(BaseModel):
    """Hyperliquid candle data."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class HyperliquidClient:
    """Hyperliquid API client with paper trading support."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.testnet_url = self.config["testnet_url"]
        self.mainnet_url = self.config["mainnet_url"]
        
        # Use testnet by default, mainnet only if live trading enabled
        self.base_url = (
            self.mainnet_url 
            if self.settings.live_trading_enabled 
            else self.testnet_url
        )
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Trading credentials (only used if live trading enabled)
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        
        self.headers = {
            "User-Agent": "BTC-Alpha-Engine/0.1.0",
            "Content-Type": "application/json",
        }
    
    def _wait_for_rate_limit(self):
        """Wait if necessary to respect rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 10 requests per second max
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                response = httpx.post(
                    url,
                    headers=self.headers,
                    json=params,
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
    
    def get_candles(self, coin: str = "BTC", interval: str = "1h",
                   start_time: Optional[int] = None,
                   end_time: Optional[int] = None) -> List[HyperliquidCandle]:
        """Get historical candle data."""
        params = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time,
                "endTime": end_time
            }
        }
        
        data = self._make_request("info", params)
        
        candles = []
        for item in data:
            candles.append(HyperliquidCandle(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                open=float(item["o"]),
                high=float(item["h"]),
                low=float(item["l"]),
                close=float(item["c"]),
                volume=float(item["v"])
            ))
        
        return candles
    
    def get_order_book(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get current order book."""
        params = {
            "type": "l2Book",
            "coin": coin
        }
        
        return self._make_request("info", params)
    
    def get_trades(self, coin: str = "BTC") -> List[Dict[str, Any]]:
        """Get recent trades."""
        params = {
            "type": "recentTrades",
            "coin": coin
        }
        
        return self._make_request("info", params)
    
    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """Get account information (requires authentication)."""
        if not self.settings.live_trading_enabled:
            logger.warning("Live trading not enabled, cannot fetch account info")
            return None
        
        if not self.public_key:
            logger.error("Public key not configured")
            return None
        
        params = {
            "type": "clearinghouseState",
            "user": self.public_key
        }
        
        return self._make_request("info", params)
    
    def place_order(self, coin: str, side: Side, quantity: float, 
                   price: Optional[float] = None,
                   order_type: OrderType = OrderType.MARKET) -> Optional[Dict[str, Any]]:
        """Place an order (requires authentication and live trading enabled)."""
        if not self.settings.live_trading_enabled:
            logger.warning("Live trading not enabled, order not placed")
            return None
        
        if not self.private_key or not self.public_key:
            logger.error("Trading credentials not configured")
            return None
        
        # TODO: Implement actual order signing and submission
        # This requires ETH signing which is complex - marking as TODO
        logger.warning("Live order submission not yet implemented - requires ETH signing")
        return None
