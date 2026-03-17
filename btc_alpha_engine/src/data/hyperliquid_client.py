"""Hyperliquid API client for price data and trading."""
import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Any

import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger

logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with retry logic and rate limiting."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.testnet_url = self.config["testnet_url"]
        self.mainnet_url = self.config["mainnet_url"]
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        
        # Use testnet by default
        self.base_url = self.testnet_url if self.settings.paper_mode else self.mainnet_url
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={
                "User-Agent": "BTC-Alpha-Engine/0.1.0",
                "Content-Type": "application/json",
            }
        )
        
        # Check if we have credentials
        self.has_auth = (
            self.settings.hyperliquid_private_key is not None 
            and self.settings.hyperliquid_public_key is not None
        )
    
    async def _make_request(
        self, 
        endpoint: str, 
        data: Optional[Dict[str, Any]] = None,
        method: str = "POST"
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}{endpoint}" if endpoint.startswith("/") else f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                if method == "GET":
                    response = await self.client.get(url, params=data)
                else:
                    response = await self.client.post(url, json=data)
                
                response.raise_for_status()
                return response.json()
            
            except httpx.HTTPStatusError as e:
                logger.error(
                    f"HTTP error: {e.response.status_code} - {e.response.text}"
                )
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
            
            except (httpx.RequestError, httpx.TimeoutException) as e:
                logger.error(f"Request error: {str(e)}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
    
    async def get_candle_snapshot(
        self, 
        coin: str = "BTC", 
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Get candle data for a coin.
        
        This is a mock implementation as the exact Hyperliquid API endpoint
        needs to be verified from official documentation.
        """
        # TODO: Replace with actual Hyperliquid API endpoint when verified
        logger.warning("Using mock implementation for Hyperliquid candle data")
        
        # Return empty list for now
        return []
    
    async def get_user_state(self) -> Dict[str, Any]:
        """Get user account state.
        
        This is a mock implementation as the exact Hyperliquid API endpoint
        needs to be verified from official documentation.
        """
        # TODO: Replace with actual Hyperliquid API endpoint when verified
        logger.warning("Using mock implementation for Hyperliquid user state")
        
        # Return mock data if no auth
        if not self.has_auth:
            return {
                "balances": [],
                "positions": [],
                "marginSummary": {
                    "accountValue": 10000.0,
                    "totalMarginUsed": 0.0,
                    "totalNtlPos": 0.0,
                    "totalRawUsd": 10000.0,
                }
            }
        
        # Return empty dict for now
        return {}
    
    async def place_order(
        self,
        coin: str,
        is_buy: bool,
        sz: float,
        limit_px: float,
        order_type: str = "Limit",
        reduce_only: bool = False,
        cloid: Optional[str] = None
    ) -> Dict[str, Any]:
        """Place an order.
        
        This is a mock implementation as the exact Hyperliquid API endpoint
        needs to be verified from official documentation.
        """
        # TODO: Replace with actual Hyperliquid API endpoint when verified
        logger.warning("Using mock implementation for Hyperliquid order placement")
        
        # Check if live trading is enabled
        if not self.settings.is_live_trading:
            logger.info("Live trading disabled, returning mock order response")
            return {
                "status": "success",
                "response": {
                    "type": "order",
                    "data": {
                        "statuses": [{
                            "filled": {
                                "oid": "mock_order_id_12345",
                                "order": {
                                    "coin": coin,
                                    "side": "B" if is_buy else "S",
                                    "sz": sz,
                                    "px": limit_px,
                                    "orderType": order_type,
                                    "reduceOnly": reduce_only,
                                    "timestamp": int(time.time() * 1000)
                                }
                            }
                        }]
                    }
                }
            }
        
        # Return empty dict for now
        return {}
    
    async def cancel_order(
        self,
        coin: str,
        oid: str
    ) -> Dict[str, Any]:
        """Cancel an order.
        
        This is a mock implementation as the exact Hyperliquid API endpoint
        needs to be verified from official documentation.
        """
        # TODO: Replace with actual Hyperliquid API endpoint when verified
        logger.warning("Using mock implementation for Hyperliquid order cancellation")
        
        # Check if live trading is enabled
        if not self.settings.is_live_trading:
            logger.info("Live trading disabled, returning mock cancel response")
            return {
                "status": "success",
                "response": {
                    "type": "cancel",
                    "data": {
                        "statuses": ["success"]
                    }
                }
            }
        
        # Return empty dict for now
        return {}
    
    async def cancel_all_orders(
        self,
        coin: str
    ) -> Dict[str, Any]:
        """Cancel all orders for a coin.
        
        This is a mock implementation as the exact Hyperliquid API endpoint
        needs to be verified from official documentation.
        """
        # TODO: Replace with actual Hyperliquid API endpoint when verified
        logger.warning("Using mock implementation for Hyperliquid cancel all orders")
        
        # Check if live trading is enabled
        if not self.settings.is_live_trading:
            logger.info("Live trading disabled, returning mock cancel all response")
            return {
                "status": "success",
                "response": {
                    "type": "cancelAll",
                    "data": {
                        "statuses": ["success"]
                    }
                }
            }
        
        # Return empty dict for now
        return {}
    
    async def close(self) -> None:
        """Close the client."""
        await self.client.aclose()
