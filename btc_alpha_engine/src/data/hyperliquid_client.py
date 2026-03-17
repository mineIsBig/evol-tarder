import asyncio
from typing import Dict, List, Optional, Any
import httpx
import json
from datetime import datetime

from ..common.config import load_settings, load_data_sources_config
from ..common.logging import get_logger


class HyperliquidClient:
    """Hyperliquid exchange client for live trading (disabled by default)."""
    
    def __init__(self):
        self.settings = load_settings()
        self.data_config = load_data_sources_config()
        self.logger = get_logger(__name__)
        
        # API configuration
        if self.settings.paper_mode:
            self.base_url = self.data_config["hyperliquid"]["testnet_url"]
        else:
            self.base_url = self.data_config["hyperliquid"]["mainnet_url"]
            
        self.timeout = self.data_config["hyperliquid"]["timeout"]
        self.retry_attempts = self.data_config["hyperliquid"]["retry_attempts"]
        self.retry_backoff = self.data_config["hyperliquid"]["retry_backoff"]
        
        # Authentication (optional for paper mode)
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        
        # HTTP client
        self.client = httpx.AsyncClient(timeout=self.timeout)
        
        # Check if live trading is enabled
        self.is_enabled = self.settings.live_trading_enabled and self.private_key is not None
        
        if self.is_enabled:
            self.logger.info("Hyperliquid client initialized for live trading")
        else:
            self.logger.info("Hyperliquid client initialized in paper mode (live trading disabled)")
    
    async def _make_request(self, endpoint: str, payload: Dict) -> Dict:
        """Make API request with retry logic."""
        if not self.is_enabled and not self.settings.paper_mode:
            raise Exception("Live trading is not enabled")
            
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                response = await self.client.post(
                    url, 
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as e:
                self.logger.warning(
                    f"API request failed (attempt {attempt + 1}/{self.retry_attempts}): {e}"
                )
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.retry_backoff * (2 ** attempt))
                else:
                    raise
        
        raise Exception(f"Failed to make request to {url} after {self.retry_attempts} attempts")
    
    async def get_account_state(self) -> Dict:
        """Get account state (paper mode fallback)."""
        if not self.is_enabled:
            # Return mock account state for paper mode
            return {
                "equity": self.settings.initial_capital,
                "available": self.settings.initial_capital,
                "positions": [],
                "orders": []
            }
        
        # TODO: Implement actual Hyperliquid API call for account state
        payload = {
            "type": "info",
            "payload": {
                "type": "account",
                "user": self.public_key
            }
        }
        
        return await self._make_request("/info", payload)
    
    async def place_order(
        self, 
        symbol: str, 
        side: str, 
        price: float, 
        size: float,
        order_type: str = "limit"
    ) -> Dict:
        """Place order (paper mode simulation)."""
        if not self.is_enabled:
            # Simulate order placement in paper mode
            self.logger.info(f"Paper order placed: {side} {size} {symbol} @ {price}")
            return {
                "status": "filled",
                "order_id": f"paper_{int(datetime.now().timestamp())}",
                "filled_size": size,
                "avg_price": price
            }
        
        # TODO: Implement actual Hyperliquid API call for order placement
        payload = {
            "type": "order",
            "payload": {
                "asset": symbol,
                "isBuy": side.lower() == "buy",
                "limitPx": str(price),
                "sz": str(size),
                "orderType": order_type,
                "reduceOnly": False
            }
        }
        
        return await self._make_request("/exchange", payload)
    
    async def cancel_order(self, order_id: str) -> Dict:
        """Cancel order (paper mode simulation)."""
        if not self.is_enabled:
            # Simulate order cancellation in paper mode
            self.logger.info(f"Paper order cancelled: {order_id}")
            return {"status": "cancelled"}
        
        # TODO: Implement actual Hyperliquid API call for order cancellation
        payload = {
            "type": "cancel",
            "payload": {
                "order_id": order_id
            }
        }
        
        return await self._make_request("/exchange", payload)
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
