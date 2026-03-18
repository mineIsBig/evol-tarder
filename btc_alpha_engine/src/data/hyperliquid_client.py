"""Hyperliquid API client for market data and trading."""
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData, Order, Fill, Position


logger = get_logger(__name__)


class HyperliquidClient:
    """Client for Hyperliquid API."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.base_url = self.config["testnet_url"] if self.settings.paper_mode else self.config["mainnet_url"]
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
        )
        
        # Check if live trading is enabled
        self.live_trading_enabled = self.settings.live_trading_enabled
        
        # Log warning if live trading is enabled but no keys are provided
        if self.live_trading_enabled and (not self.settings.hyperliquid_private_key or not self.settings.hyperliquid_public_key):
            logger.warning("Live trading is enabled but API keys are not configured. Falling back to paper mode.")
            self.live_trading_enabled = False
    
    async def _rate_limit(self) -> None:
        """Apply rate limiting."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 100ms minimum between requests
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            await asyncio.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def _make_request(self, endpoint: str, data: Dict[str, Any], method: str = "POST") -> Dict[str, Any]:
        """Make API request with retry logic."""
        await self._rate_limit()
        
        for attempt in range(self.retry_attempts):
            try:
                if method == "POST":
                    response = await self.client.post(endpoint, json=data)
                else:
                    response = await self.client.get(endpoint, params=data)
                
                response.raise_for_status()
                return response.json()
            
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
            
            except Exception as e:
                logger.error(f"Error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
    
    async def get_candle_snapshot(
        self, 
        coin: str = "BTC", 
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[MarketData]:
        """Get candle snapshot data."""
        # This is a simplified implementation - in reality, you would need to
        # implement the actual Hyperliquid API calls according to their documentation
        
        # For now, we'll return an empty list and log that this needs implementation
        logger.warning("Hyperliquid candle snapshot not implemented - using mock data")
        return []
    
    async def get_user_state(self) -> Dict[str, Any]:
        """Get user account state."""
        if not self.live_trading_enabled:
            # Return mock data for paper trading
            return {
                "equity": 10000.0,
                "cash": 10000.0,
                "marginUsed": 0.0,
                "marginAvailable": 10000.0,
                "unrealizedPnl": 0.0,
                "realizedPnl": 0.0,
                "positions": [],
                "orders": []
            }
        
        # This is a simplified implementation - in reality, you would need to
        # implement the actual Hyperliquid API calls according to their documentation
        logger.warning("Hyperliquid user state not implemented - using mock data")
        return {
            "equity": 10000.0,
            "cash": 10000.0,
            "marginUsed": 0.0,
            "marginAvailable": 10000.0,
            "unrealizedPnl": 0.0,
            "realizedPnl": 0.0,
            "positions": [],
            "orders": []
        }
    
    async def place_order(self, order: Order) -> Dict[str, Any]:
        """Place an order."""
        if not self.live_trading_enabled:
            # Return mock response for paper trading
            return {
                "status": "success",
                "order_id": f"paper_{order.order_id}",
                "timestamp": int(datetime.utcnow().timestamp() * 1000)
            }
        
        # This is a simplified implementation - in reality, you would need to
        # implement the actual Hyperliquid API calls according to their documentation
        logger.warning("Hyperliquid order placement not implemented - using mock response")
        return {
            "status": "success",
            "order_id": order.order_id,
            "timestamp": int(datetime.utcnow().timestamp() * 1000)
        }
    
    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel an order."""
        if not self.live_trading_enabled:
            # Return mock response for paper trading
            return {
                "status": "success",
                "order_id": order_id,
                "timestamp": int(datetime.utcnow().timestamp() * 1000)
            }
        
        # This is a simplified implementation - in reality, you would need to
        # implement the actual Hyperliquid API calls according to their documentation
        logger.warning("Hyperliquid order cancellation not implemented - using mock response")
        return {
            "status": "success",
            "order_id": order_id,
            "timestamp": int(datetime.utcnow().timestamp() * 1000)
        }
    
    async def cancel_all_orders(self, symbol: str) -> Dict[str, Any]:
        """Cancel all orders for a symbol."""
        if not self.live_trading_enabled:
            # Return mock response for paper trading
            return {
                "status": "success",
                "timestamp": int(datetime.utcnow().timestamp() * 1000)
            }
        
        # This is a simplified implementation - in reality, you would need to
        # implement the actual Hyperliquid API calls according to their documentation
        logger.warning("Hyperliquid cancel all orders not implemented - using mock response")
        return {
            "status": "success",
            "timestamp": int(datetime.utcnow().timestamp() * 1000)
        }
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()
