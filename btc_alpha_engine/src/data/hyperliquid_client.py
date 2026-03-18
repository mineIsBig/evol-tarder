"""Hyperliquid API client for market data and trading."""
import time
import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import httpx
from pydantic import BaseModel

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData


logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with paper trading support."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.live_trading_enabled = self.settings.live_trading_enabled
        self.paper_mode = self.settings.paper_mode
        
        # Use testnet by default, mainnet only if explicitly enabled
        if self.live_trading_enabled and not self.paper_mode:
            self.base_url = self.config["mainnet_url"]
            logger.warning("LIVE TRADING ENABLED - Using Hyperliquid mainnet")
        else:
            self.base_url = self.config["testnet_url"]
            logger.info("Using Hyperliquid testnet (paper mode)" if self.paper_mode else "Using Hyperliquid testnet")
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Authentication (only for live trading)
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
        min_interval = 0.1  # 10 requests per second
        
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
                    json=payload,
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
    
    def get_candle_snapshot(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[MarketData]:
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
        
        result = []
        for item in data:
            try:
                market_data = MarketData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=coin,
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"])
                )
                result.append(market_data)
            except (KeyError, ValueError) as e:
                logger.warning(f"Skipping invalid candle data: {item}, error: {e}")
        
        return result
    
    def get_all_mids(self) -> Dict[str, float]:
        """Get all mid prices."""
        payload = {"type": "allMids"}
        return self._make_request("info", payload)
    
    def get_user_fills(self, address: Optional[str] = None) -> List[Dict]:
        """Get user fills. Requires authentication."""
        if not self.live_trading_enabled:
            logger.warning("Cannot get user fills in paper mode without auth")
            return []
        
        addr = address or self.public_key
        if not addr:
            logger.error("No address provided for user fills")
            return []
        
        payload = {
            "type": "userFills",
            "user": addr
        }
        return self._make_request("info", payload)
    
    def get_open_orders(self, address: Optional[str] = None) -> List[Dict]:
        """Get open orders. Requires authentication."""
        if not self.live_trading_enabled:
            logger.warning("Cannot get open orders in paper mode without auth")
            return []
        
        addr = address or self.public_key
        if not addr:
            logger.error("No address provided for open orders")
            return []
        
        payload = {
            "type": "openOrders",
            "user": addr
        }
        return self._make_request("info", payload)
    
    def place_order(
        self,
        coin: str,
        is_buy: bool,
        size: float,
        price: Optional[float] = None,
        order_type: str = "Limit"
    ) -> Dict:
        """Place an order. Only works in live trading mode."""
        if not self.live_trading_enabled:
            logger.error("Cannot place orders: live trading is disabled")
            return {"status": "error", "message": "Live trading disabled"}
        
        if not self.private_key or not self.public_key:
            logger.error("Cannot place orders: no authentication configured")
            return {"status": "error", "message": "No authentication"}
        
        # TODO: Implement actual order signing and submission
        # This requires ETH signing which is complex
        logger.warning("Order placement not fully implemented - requires ETH signing")
        
        return {
            "status": "success",
            "message": "Order would be placed (paper mode)",
            "coin": coin,
            "is_buy": is_buy,
            "size": size,
            "price": price,
            "order_type": order_type
        }
    
    def cancel_order(self, coin: str, oid: int) -> Dict:
        """Cancel an order. Only works in live trading mode."""
        if not self.live_trading_enabled:
            logger.error("Cannot cancel orders: live trading is disabled")
            return {"status": "error", "message": "Live trading disabled"}
        
        # TODO: Implement actual order cancellation
        logger.warning("Order cancellation not fully implemented - requires ETH signing")
        
        return {
            "status": "success",
            "message": "Order would be cancelled (paper mode)",
            "coin": coin,
            "oid": oid
        }
    
    def cancel_all_orders(self, coin: Optional[str] = None) -> Dict:
        """Cancel all orders. Only works in live trading mode."""
        if not self.live_trading_enabled:
            logger.error("Cannot cancel orders: live trading is disabled")
            return {"status": "error", "message": "Live trading disabled"}
        
        # TODO: Implement actual order cancellation
        logger.warning("Bulk order cancellation not fully implemented - requires ETH signing")
        
        return {
            "status": "success",
            "message": "All orders would be cancelled (paper mode)",
            "coin": coin
        }
    
    async def close(self):
        """Placeholder for async close."""
        pass
