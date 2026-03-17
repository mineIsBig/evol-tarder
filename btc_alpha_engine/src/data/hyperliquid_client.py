"""Hyperliquid API client for trading."""

import asyncio
import hashlib
import hmac
import json
import time
from typing import Any, Dict, List, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.common.config import get_settings
from src.common.logging import get_logger
from src.common.types import Order, OrderStatus, OrderType, Side

logger = get_logger(__name__)


class HyperliquidClient:
    """Client for Hyperliquid trading API."""
    
    def __init__(self, use_testnet: bool = True):
        self.settings = get_settings()
        self.config = self.settings.hyperliquid
        self.use_testnet = use_testnet
        
        # Determine base URL
        self.base_url = self.config.testnet_url if use_testnet else self.config.mainnet_url
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.config.timeout,
        )
        
        # Authentication
        self.private_key = self.config.private_key
        self.public_key = self.config.public_key
        
        # Check if we have credentials
        self.has_credentials = bool(self.private_key and self.public_key)
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    def _sign_request(self, data: Dict[str, Any]) -> str:
        """Sign request data with private key."""
        if not self.private_key:
            raise ValueError("Private key not configured")
        
        message = json.dumps(data, separators=(",", ":"))
        signature = hmac.new(
            bytes.fromhex(self.private_key),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return signature
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    async def _make_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Make an API request with retry logic."""
        try:
            response = await self.client.post(endpoint, json=data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(
                "HTTP error in Hyperliquid API request",
                endpoint=endpoint,
                status_code=e.response.status_code,
                error=str(e)
            )
            raise
        except Exception as e:
            logger.error(
                "Error in Hyperliquid API request",
                endpoint=endpoint,
                error=str(e)
            )
            raise
    
    async def get_user_state(self) -> Dict[str, Any]:
        """Get user account state.
        
        Returns:
            Account state information
        """
        endpoint = "/info"
        data = {
            "type": "clearinghouseState",
            "user": self.public_key
        }
        
        try:
            return await self._make_request(endpoint, data)
        except Exception as e:
            logger.error("Failed to get user state", error=str(e))
            raise
    
    async def get_positions(self) -> List[Dict[str, Any]]:
        """Get current positions.
        
        Returns:
            List of position objects
        """
        try:
            state = await self.get_user_state()
            return state.get("assetPositions", [])
        except Exception as e:
            logger.error("Failed to get positions", error=str(e))
            raise
    
    async def get_open_orders(self) -> List[Dict[str, Any]]:
        """Get open orders.
        
        Returns:
            List of open order objects
        """
        try:
            state = await self.get_user_state()
            return state.get("openOrders", [])
        except Exception as e:
            logger.error("Failed to get open orders", error=str(e))
            raise
    
    async def place_order(
        self,
        symbol: str,
        side: Side,
        order_type: OrderType,
        quantity: float,
        price: Optional[float] = None,
        reduce_only: bool = False
    ) -> Dict[str, Any]:
        """Place an order.
        
        Args:
            symbol: Trading symbol
            side: Order side (LONG/SHORT)
            order_type: Order type (MARKET/LIMIT)
            quantity: Order quantity
            price: Order price (for limit orders)
            reduce_only: Whether order is reduce-only
            
        Returns:
            Order response
        """
        if not self.has_credentials:
            raise ValueError("Trading credentials not configured")
        
        endpoint = "/exchange"
        
        # Build order payload
        order = {
            "asset": symbol,
            "isBuy": side == Side.LONG,
            "limitPx": str(price) if price else "0",
            "sz": str(quantity),
            "reduceOnly": reduce_only,
            "orderType": {
                "limit": {"tif": "Gtc"}
            } if order_type == OrderType.LIMIT else {
                "market": {}
            }
        }
        
        data = {
            "action": {
                "type": "order",
                "orders": [order]
            },
            "nonce": int(time.time() * 1000)
        }
        
        # Sign the request
        signature = self._sign_request(data)
        
        # Add signature to request
        full_request = {
            "action": data,
            "nonce": data["nonce"],
            "signature": signature
        }
        
        try:
            return await self._make_request(endpoint, full_request)
        except Exception as e:
            logger.error("Failed to place order", error=str(e))
            raise
    
    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel an order.
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            Cancel response
        """
        if not self.has_credentials:
            raise ValueError("Trading credentials not configured")
        
        endpoint = "/exchange"
        
        data = {
            "action": {
                "type": "cancel",
                "cancels": [{
                    "asset": "BTC",
                    "oid": order_id
                }]
            },
            "nonce": int(time.time() * 1000)
        }
        
        # Sign the request
        signature = self._sign_request(data)
        
        # Add signature to request
        full_request = {
            "action": data,
            "nonce": data["nonce"],
            "signature": signature
        }
        
        try:
            return await self._make_request(endpoint, full_request)
        except Exception as e:
            logger.error("Failed to cancel order", error=str(e))
            raise
    
    async def cancel_all_orders(self, symbol: str = "BTC") -> Dict[str, Any]:
        """Cancel all orders for a symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Cancel response
        """
        if not self.has_credentials:
            raise ValueError("Trading credentials not configured")
        
        endpoint = "/exchange"
        
        data = {
            "action": {
                "type": "cancelAll",
                "asset": symbol
            },
            "nonce": int(time.time() * 1000)
        }
        
        # Sign the request
        signature = self._sign_request(data)
        
        # Add signature to request
        full_request = {
            "action": data,
            "nonce": data["nonce"],
            "signature": signature
        }
        
        try:
            return await self._make_request(endpoint, full_request)
        except Exception as e:
            logger.error("Failed to cancel all orders", error=str(e))
            raise
    
    async def flatten_position(self, symbol: str = "BTC") -> Dict[str, Any]:
        """Flatten position for a symbol with a market order.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Order response
        """
        try:
            # Get current position
            positions = await self.get_positions()
            
            # Find BTC position
            btc_position = None
            for pos in positions:
                if pos.get("position", {}).get("coin") == symbol:
                    btc_position = pos
                    break
            
            if not btc_position:
                logger.info("No position to flatten")
                return {"status": "no_position"}
            
            # Get position size
            position_size = float(btc_position["position"]["szi"])
            
            if position_size == 0:
                logger.info("Position already flat")
                return {"status": "already_flat"}
            
            # Determine side to flatten
            side = Side.SHORT if position_size > 0 else Side.LONG
            quantity = abs(position_size)
            
            # Place market order to flatten
            return await self.place_order(
                symbol=symbol,
                side=side,
                order_type=OrderType.MARKET,
                quantity=quantity,
                reduce_only=True
            )
            
        except Exception as e:
            logger.error("Failed to flatten position", error=str(e))
            raise
    
    async def get_market_data(self, symbol: str = "BTC") -> Dict[str, Any]:
        """Get market data for a symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Market data
        """
        endpoint = "/info"
        data = {
            "type": "metaAndAssetCtxs"
        }
        
        try:
            response = await self._make_request(endpoint, data)
            
            # Find BTC data
            meta = response.get("meta", {})
            ctxs = response.get("ctxs", [])
            assets = meta.get("universe", [])
            
            for i, asset in enumerate(assets):
                if asset.get("name") == symbol and i < len(ctxs):
                    return ctxs[i]
            
            raise ValueError(f"Market data not found for {symbol}")
            
        except Exception as e:
            logger.error("Failed to get market data", error=str(e))
            raise