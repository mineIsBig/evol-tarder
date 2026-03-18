import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
import httpx
import json

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData, Order, OrderStatus, Side


logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with paper trading fallback."""
    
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
        
        # Use testnet by default
        self.base_url = self.testnet_url
        
        # Check if we have auth credentials
        self.has_auth = bool(self.private_key and self.public_key)
        
        # Paper trading mode when no auth or explicitly enabled
        self.paper_mode = self.settings.paper_mode or not self.has_auth
        
        logger.info(f"Hyperliquid client initialized. Paper mode: {self.paper_mode}, Has auth: {self.has_auth}")
        
        # Paper trading state
        self._paper_positions = {}
        self._paper_orders = {}
        self._paper_balance = self.settings.initial_capital
    
    def _make_request(self, endpoint: str, data: Dict[str, Any], is_auth: bool = False) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}{endpoint}"
        
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "BTC-Alpha-Engine/0.1.0",
        }
        
        for attempt in range(self.retry_attempts):
            try:
                response = httpx.post(
                    url,
                    headers=headers,
                    json=data,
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
        """Get candle snapshot data."""
        # For paper mode, we would normally fetch real data but return empty
        # In a real implementation, this would call the Hyperliquid API
        
        # This is a simplified implementation - in reality, we'd fetch from Hyperliquid
        logger.info(f"Fetching candle data for {coin} from {start_time} to {end_time}")
        
        # Return empty list for now - in a real implementation this would fetch actual data
        return []
    
    def get_user_state(self) -> Dict[str, Any]:
        """Get user state (positions, balances, etc.)."""
        if self.paper_mode:
            return {
                "balance": self._paper_balance,
                "positions": self._paper_positions,
                "orders": self._paper_orders
            }
        
        if not self.has_auth:
            logger.warning("No auth credentials, returning empty state")
            return {
                "balance": 0,
                "positions": {},
                "orders": {}
            }
        
        # In a real implementation, this would call the Hyperliquid API
        # For now, we'll return paper trading state even in live mode if no auth
        logger.warning("Live mode requested but no auth - falling back to paper state")
        return {
            "balance": self._paper_balance,
            "positions": self._paper_positions,
            "orders": self._paper_orders
        }
    
    def place_order(
        self, 
        coin: str,
        side: Side,
        amount: float,
        price: Optional[float] = None,
        order_type: str = "limit"
    ) -> Dict[str, Any]:
        """Place an order."""
        if self.paper_mode or not self.settings.live_trading_enabled:
            return self._place_paper_order(coin, side, amount, price, order_type)
        
        if not self.has_auth:
            logger.error("Live trading requested but no auth credentials")
            raise RuntimeError("Live trading requested but no auth credentials")
        
        # In a real implementation, this would call the Hyperliquid API
        logger.info(f"Placing live order: {side} {amount} {coin} @ {price}")
        
        # For now, simulate success
        order_id = f"live_order_{int(time.time() * 1000)}"
        return {
            "status": "success",
            "order_id": order_id
        }
    
    def _place_paper_order(
        self, 
        coin: str,
        side: Side,
        amount: float,
        price: Optional[float] = None,
        order_type: str = "limit"
    ) -> Dict[str, Any]:
        """Place a paper order."""
        order_id = f"paper_order_{int(time.time() * 1000)}"
        
        # Store the order
        self._paper_orders[order_id] = {
            "coin": coin,
            "side": side.value,
            "amount": amount,
            "price": price,
            "type": order_type,
            "status": "open",
            "timestamp": datetime.utcnow()
        }
        
        logger.info(f"Placed paper order {order_id}: {side} {amount} {coin} @ {price}")
        
        return {
            "status": "success",
            "order_id": order_id
        }
    
    def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel an order."""
        if self.paper_mode or not self.settings.live_trading_enabled:
            return self._cancel_paper_order(order_id)
        
        if not self.has_auth:
            logger.error("Live trading requested but no auth credentials")
            raise RuntimeError("Live trading requested but no auth credentials")
        
        # In a real implementation, this would call the Hyperliquid API
        logger.info(f"Cancelling live order: {order_id}")
        
        # For now, simulate success
        return {
            "status": "success"
        }
    
    def _cancel_paper_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel a paper order."""
        if order_id in self._paper_orders:
            self._paper_orders[order_id]["status"] = "cancelled"
            logger.info(f"Cancelled paper order: {order_id}")
            return {
                "status": "success"
            }
        else:
            logger.warning(f"Paper order not found: {order_id}")
            return {
                "status": "error",
                "message": "Order not found"
            }
    
    def cancel_all_orders(self, coin: Optional[str] = None) -> Dict[str, Any]:
        """Cancel all orders."""
        if self.paper_mode or not self.settings.live_trading_enabled:
            return self._cancel_all_paper_orders(coin)
        
        if not self.has_auth:
            logger.error("Live trading requested but no auth credentials")
            raise RuntimeError("Live trading requested but no auth credentials")
        
        # In a real implementation, this would call the Hyperliquid API
        logger.info(f"Cancelling all live orders for {coin or 'all coins'}")
        
        # For now, simulate success
        return {
            "status": "success"
        }
    
    def _cancel_all_paper_orders(self, coin: Optional[str] = None) -> Dict[str, Any]:
        """Cancel all paper orders."""
        cancelled_count = 0
        for order_id, order in self._paper_orders.items():
            if order["status"] == "open" and (coin is None or order["coin"] == coin):
                order["status"] = "cancelled"
                cancelled_count += 1
        
        logger.info(f"Cancelled {cancelled_count} paper orders")
        return {
            "status": "success",
            "cancelled_count": cancelled_count
        }
    
    def update_paper_positions(self, positions: Dict[str, Any]):
        """Update paper trading positions."""
        self._paper_positions.update(positions)
    
    def update_paper_balance(self, balance: float):
        """Update paper trading balance."""
        self._paper_balance = balance
    
    async def close(self):
        """Close the HTTP client."""
        pass  # httpx client doesn't need explicit closing in this implementation
