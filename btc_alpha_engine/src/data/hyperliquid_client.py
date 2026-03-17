import asyncio
import httpx
import time
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging
import json

from src.common.config import load_config
from src.common.types import Order, OrderStatus, TradeSide, OrderType

logger = logging.getLogger(__name__)


class HyperliquidClient:
    def __init__(self):
        config = load_config()
        self.hyperliquid_config = config.get("data_sources", {}).get("hyperliquid", {})
        
        self.testnet_url = self.hyperliquid_config.get("testnet_url", "https://api.hyperliquid-testnet.xyz")
        self.mainnet_url = self.hyperliquid_config.get("mainnet_url", "https://api.hyperliquid.xyz")
        self.private_key = self.hyperliquid_config.get("private_key", "")
        self.public_key = self.hyperliquid_config.get("public_key", "")
        self.use_testnet = self.hyperliquid_config.get("use_testnet", True)
        self.timeout = self.hyperliquid_config.get("timeout_seconds", 10)
        self.retry_attempts = self.hyperliquid_config.get("retry_attempts", 3)
        self.retry_backoff = self.hyperliquid_config.get("retry_backoff_seconds", 0.5)
        
        # Determine which URL to use
        self.base_url = self.testnet_url if self.use_testnet else self.mainnet_url
        
        # Create HTTP client
        self.client = httpx.AsyncClient(timeout=self.timeout)
        
        # Check if we have credentials
        self.has_credentials = bool(self.private_key and self.public_key)
        if not self.has_credentials:
            logger.warning("Hyperliquid credentials not configured - using paper trading mode")
        
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
        
    async def _make_request(self, endpoint: str, payload: Dict) -> Optional[Dict]:
        """Make HTTP request to Hyperliquid API with retry logic."""
        url = f"{self.base_url}{endpoint}"
        
        headers = {
            "Content-Type": "application/json",
        }
        
        for attempt in range(self.retry_attempts):
            try:
                response = await self.client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                return response.json()
                
            except httpx.HTTPStatusError as e:
                logger.warning(f"HTTP error {e.response.status_code} for {url}: {e}")
                if e.response.status_code == 429:  # Rate limit
                    wait_time = self.retry_backoff * (2 ** attempt)
                    logger.info(f"Rate limited, waiting {wait_time}s")
                    await asyncio.sleep(wait_time)
                    continue
                elif e.response.status_code >= 500:  # Server error
                    if attempt < self.retry_attempts - 1:
                        wait_time = self.retry_backoff * (2 ** attempt)
                        logger.info(f"Server error, retrying in {wait_time}s")
                        await asyncio.sleep(wait_time)
                        continue
                # For client errors or final attempt, re-raise
                raise
                
            except Exception as e:
                logger.error(f"Request failed for {url}: {e}")
                if attempt < self.retry_attempts - 1:
                    wait_time = self.retry_backoff * (2 ** attempt)
                    logger.info(f"Retrying in {wait_time}s")
                    await asyncio.sleep(wait_time)
                    continue
                raise
                
        return None
        
    async def get_account_info(self) -> Optional[Dict]:
        """Get account information."""
        if not self.has_credentials:
            logger.info("No credentials - returning mock account info")
            return self._get_mock_account_info()
            
        payload = {
            "method": "info",
            "params": {
                "type": "accountSummary",
                "user": self.public_key
            }
        }
        
        return await self._make_request("/info", payload)
        
    async def get_positions(self) -> Optional[List[Dict]]:
        """Get current positions."""
        if not self.has_credentials:
            logger.info("No credentials - returning mock positions")
            return []
            
        account_info = await self.get_account_info()
        if account_info and "assetPositions" in account_info:
            return account_info["assetPositions"]
        return []
        
    async def place_order(self, symbol: str, side: TradeSide, quantity: float, 
                         order_type: OrderType, price: Optional[float] = None,
                         reduce_only: bool = False) -> Optional[Dict]:
        """Place an order."""
        if not self.has_credentials:
            logger.info("No credentials - returning mock order")
            return self._create_mock_order(symbol, side, quantity, order_type, price)
            
        # Convert TradeSide to Hyperliquid format
        hl_side = "B" if side == TradeSide.LONG else "S"
        
        # Prepare order payload
        order_payload = {
            "asset": symbol,
            "isBuy": hl_side == "B",
            "reduceOnly": reduce_only,
            "limitPx": str(price) if price else "0",
            "sz": str(quantity)
        }
        
        payload = {
            "method": "order",
            "params": {
                "orders": [order_payload]
            }
        }
        
        if self.private_key:
            # TODO: Add proper signature implementation
            # This is a placeholder - real implementation would sign the payload
            payload["nonce"] = int(time.time() * 1000)
            
        return await self._make_request("/order", payload)
        
    async def cancel_order(self, order_id: str) -> Optional[Dict]:
        """Cancel an order by ID."""
        if not self.has_credentials:
            logger.info("No credentials - returning mock cancel")
            return {"status": "success", "message": "Mock cancel"}
            
        payload = {
            "method": "cancel",
            "params": {
                "orders": [{"oid": order_id}]
            }
        }
        
        if self.private_key:
            # TODO: Add proper signature implementation
            payload["nonce"] = int(time.time() * 1000)
            
        return await self._make_request("/cancel", payload)
        
    async def cancel_all_orders(self, symbol: str) -> Optional[Dict]:
        """Cancel all orders for a symbol."""
        if not self.has_credentials:
            logger.info("No credentials - returning mock cancel all")
            return {"status": "success", "message": "Mock cancel all"}
            
        payload = {
            "method": "cancelAll",
            "params": {
                "asset": symbol
            }
        }
        
        if self.private_key:
            # TODO: Add proper signature implementation
            payload["nonce"] = int(time.time() * 1000)
            
        return await self._make_request("/cancelAll", payload)
        
    def _get_mock_account_info(self) -> Dict:
        """Get mock account information for paper trading."""
        return {
            "balances": [
                {"coin": "USDC", "walletBalance": "100000.0", "unrealizedPnl": "0.0"}
            ],
            "assetPositions": [],
            "time": int(time.time() * 1000)
        }
        
    def _create_mock_order(self, symbol: str, side: TradeSide, quantity: float, 
                          order_type: OrderType, price: Optional[float]) -> Dict:
        """Create a mock order for paper trading."""
        return {
            "status": "success",
            "response": {
                "type": "order",
                "data": {
                    "orderId": f"mock_{int(time.time() * 1000)}",
                    "status": "filled" if order_type == OrderType.MARKET else "open"
                }
            }
        }
