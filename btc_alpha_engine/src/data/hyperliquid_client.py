"""Hyperliquid API client for market data and trading."""
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import Order, OrderSide, OrderType, PositionSide

logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with retry logic and rate limiting."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.testnet_url = self.config["testnet_url"]
        self.mainnet_url = self.config["mainnet_url"]
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Use testnet by default
        self.base_url = self.testnet_url if self.settings.paper_mode else self.mainnet_url
        
        # Check if live trading is enabled
        self.live_trading_enabled = self.settings.live_trading_enabled
        
        logger.info(f"Hyperliquid client initialized. Live trading: {self.live_trading_enabled}")
        if not self.live_trading_enabled:
            logger.info("Live trading is DISABLED. Using paper mode.")
    
    def _wait_for_rate_limit(self):
        """Wait if necessary to respect rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 100ms minimum between requests
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, endpoint: str, method: str = "GET", 
                      params: Dict[str, Any] = None, 
                      data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}/{endpoint}"
        
        # If live trading is not enabled, don't make actual requests
        if not self.live_trading_enabled and endpoint != "info":
            logger.debug(f"Live trading disabled. Skipping request to {endpoint}")
            return {"status": "mock", "data": {}}
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                if method.upper() == "GET":
                    response = httpx.get(
                        url,
                        params=params,
                        timeout=self.timeout
                    )
                elif method.upper() == "POST":
                    response = httpx.post(
                        url,
                        json=data,
                        timeout=self.timeout
                    )
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
                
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
    
    def get_candle_snapshot(self, coin: str, interval: str, 
                           start_time: int, end_time: int) -> List[Dict[str, Any]]:
        """Get candle snapshot data."""
        params = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time,
                "endTime": end_time
            }
        }
        
        data = self._make_request("info", "POST", data=params)
        return data.get("candles", [])
    
    def get_user_state(self) -> Dict[str, Any]:
        """Get user account state."""
        if not self.live_trading_enabled:
            # Return mock data for paper trading
            return {
                "balances": [{"coin": "USDC", "walletBalance": "100000.0"}],
                "assetPositions": [],
                "marginSummary": {
                    "accountValue": "100000.0",
                    "totalMarginUsed": "0.0",
                    "totalNtlPos": "0.0",
                    "totalRawUsd": "100000.0"
                }
            }
        
        params = {
            "type": "clearinghouseState",
            "req": {
                "user": self.public_key
            }
        }
        
        data = self._make_request("info", "POST", data=params)
        return data
    
    def place_order(self, order: Order) -> Dict[str, Any]:
        """Place an order (mock implementation for paper trading)."""
        if not self.live_trading_enabled:
            # Mock order placement for paper trading
            logger.info(f"Paper trading: Placing mock order {order.order_id}")
            return {
                "status": "success",
                "response": {
                    "type": "order",
                    "data": {
                        "statuses": [{"filled": {"oid": order.order_id}}]
                    }
                }
            }
        
        # TODO: Implement actual order placement when live trading is enabled
        # This would require proper signature generation and authentication
        logger.warning("Live trading not implemented yet. Order not placed.")
        return {
            "status": "error",
            "message": "Live trading not implemented"
        }
    
    def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel an order (mock implementation for paper trading)."""
        if not self.live_trading_enabled:
            # Mock order cancellation for paper trading
            logger.info(f"Paper trading: Cancelling mock order {order_id}")
            return {
                "status": "success",
                "response": {
                    "type": "order",
                    "data": {
                        "statuses": ["success"]
                    }
                }
            }
        
        # TODO: Implement actual order cancellation when live trading is enabled
        logger.warning("Live trading not implemented yet. Order not cancelled.")
        return {
            "status": "error",
            "message": "Live trading not implemented"
        }
    
    def get_open_orders(self) -> List[Dict[str, Any]]:
        """Get open orders."""
        if not self.live_trading_enabled:
            # Return empty list for paper trading
            return []
        
        # TODO: Implement actual open orders retrieval when live trading is enabled
        logger.warning("Live trading not implemented yet. No open orders retrieved.")
        return []
    
    def get_positions(self) -> List[Dict[str, Any]]:
        """Get current positions."""
        if not self.live_trading_enabled:
            # Return empty list for paper trading
            return []
        
        # TODO: Implement actual positions retrieval when live trading is enabled
        logger.warning("Live trading not implemented yet. No positions retrieved.")
        return []
    
    async def close(self):
        """Close any connections (placeholder for async support)."""
        pass


if __name__ == "__main__":
    # Test the client
    client = HyperliquidClient()
    print(f"Client initialized with base_url: {client.base_url}")
    print(f"Live trading enabled: {client.live_trading_enabled}")