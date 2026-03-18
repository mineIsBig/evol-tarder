"""Hyperliquid API client for market data and trading."""
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx
from pydantic import BaseModel

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger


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
    """Hyperliquid API client with paper trading fallback."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.live_trading_enabled = self.settings.live_trading_enabled
        
        # Use testnet by default, mainnet only if live trading enabled
        if self.live_trading_enabled:
            self.base_url = self.config["mainnet_url"]
            logger.warning("LIVE TRADING ENABLED - Using Hyperliquid mainnet")
        else:
            self.base_url = self.config["testnet_url"]
            logger.info("Paper mode - Using Hyperliquid testnet")
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Check for API keys
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        
        if not self.private_key or not self.public_key:
            logger.info("No Hyperliquid API keys configured - using paper trading mode")
        
        self.headers = {
            "User-Agent": "BTC-Alpha-Engine/0.1.0",
            "Content-Type": "application/json",
        }
    
    def _wait_for_rate_limit(self) -> None:
        """Wait if necessary to respect rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 10 requests per second max
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, endpoint: str, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                response = httpx.post(
                    url,
                    headers=self.headers,
                    json=payload or {},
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
    
    def get_candles(
        self, 
        coin: str = "BTC", 
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[HyperliquidCandle]:
        """Get candle data from Hyperliquid."""
        payload = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time,
                "endTime": end_time
            }
        }
        
        data = self._make_request("info", payload)
        
        candles = []
        for item in data:
            try:
                # Hyperliquid returns: [timestamp, open, high, low, close, volume]
                candles.append(HyperliquidCandle(
                    timestamp=datetime.fromtimestamp(item[0] / 1000),
                    open=float(item[1]),
                    high=float(item[2]),
                    low=float(item[3]),
                    close=float(item[4]),
                    volume=float(item[5])
                ))
            except (IndexError, ValueError) as e:
                logger.warning(f"Skipping invalid candle data: {item}, error: {e}")
        
        return candles
    
    def get_order_book(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get order book snapshot."""
        payload = {
            "type": "l2Book",
            "coin": coin
        }
        return self._make_request("info", payload)
    
    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """Get account information. Returns None if not authenticated."""
        if not self.public_key:
            logger.warning("No public key configured - cannot fetch account info")
            return None
        
        payload = {
            "type": "clearinghouseState",
            "user": self.public_key
        }
        return self._make_request("info", payload)
    
    def place_order(
        self,
        coin: str,
        side: str,
        size: float,
        price: Optional[float] = None,
        order_type: str = "market"
    ) -> Dict[str, Any]:
        """Place an order. Only works if live trading is enabled and keys are configured."""
        if not self.live_trading_enabled:
            logger.error("Live trading is disabled - cannot place orders")
            return {"error": "Live trading disabled"}
        
        if not self.private_key or not self.public_key:
            logger.error("No API keys configured - cannot place orders")
            return {"error": "No API keys configured"}
        
        # TODO: Implement actual order signing and submission
        # This requires ETH-style signing which is complex
        # For now, return a mock response
        logger.warning("Order placement not fully implemented - requires ETH signing")
        return {
            "status": "mock_order",
            "coin": coin,
            "side": side,
            "size": size,
            "price": price,
            "order_type": order_type
        }
    
    async def close(self):
        """Close the HTTP client."""
        pass  # For compatibility with async context
