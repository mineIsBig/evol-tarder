"""Hyperliquid API client for trading and market data."""
import asyncio
from typing import Any, Dict, List, Optional

import httpx

from src.common.config import load_settings
from src.common.logging import get_logger


logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with paper trading fallback."""
    
    def __init__(self):
        self.settings = load_settings()
        self.live_trading_enabled = self.settings.live_trading.enabled
        self.paper_mode = self.settings.live_trading.paper_mode
        
        # Use testnet by default for safety
        self.base_url = self.settings.hyperliquid.testnet_url
        self.timeout = self.settings.hyperliquid.timeout
        self.retry_attempts = self.settings.hyperliquid.retry_attempts
        self.retry_backoff = self.settings.hyperliquid.retry_backoff
        
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={"Content-Type": "application/json"}
        )
        
        logger.info(f"Hyperliquid client initialized (live={self.live_trading_enabled}, paper={self.paper_mode})")
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def _make_request(self, endpoint: str, payload: Dict[str, Any]) -> Optional[Dict]:
        """Make a request with retry logic."""
        for attempt in range(self.retry_attempts):
            try:
                response = await self.client.post(endpoint, json=payload)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{self.retry_attempts}): {e}")
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.retry_backoff * (2 ** attempt))
                else:
                    logger.error(f"Request failed after {self.retry_attempts} attempts: {e}")
                    return None
        return None
    
    async def get_all_mids(self) -> Optional[Dict[str, str]]:
        """Get all mid prices."""
        payload = {"type": "allMids"}
        response = await self._make_request("/info", payload)
        return response
    
    async def get_candle_snapshot(self, coin: str = "BTC", interval: str = "1h", 
                                  start_time: Optional[int] = None, 
                                  end_time: Optional[int] = None) -> Optional[List[Dict]]:
        """Get candlestick data."""
        payload = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time,
                "endTime": end_time
            }
        }
        return await self._make_request("/info", payload)
    
    async def get_open_orders(self, address: str) -> Optional[List[Dict]]:
        """Get open orders for an address."""
        payload = {"type": "openOrders", "user": address}
        return await self._make_request("/info", payload)
    
    async def get_user_fills(self, address: str) -> Optional[List[Dict]]:
        """Get user fills."""
        payload = {"type": "userFills", "user": address}
        return await self._make_request("/info", payload)
    
    async def get_user_state(self, address: str) -> Optional[Dict]:
        """Get user state including positions."""
        payload = {"type": "clearinghouseState", "user": address}
        return await self._make_request("/info", payload)
    
    async def place_order(self, order: Dict[str, Any]) -> Optional[Dict]:
        """Place an order - ONLY if live trading is enabled."""
        if not self.live_trading_enabled:
            logger.warning("Live trading is disabled. Order not submitted.")
            return None
        
        # TODO: Implement actual order signing and submission
        # This requires wallet integration which is disabled by default
        logger.info(f"Order placement requested: {order}")
        logger.warning("Live order submission not implemented - requires wallet setup")
        return None
    
    async def cancel_order(self, coin: str, oid: int) -> Optional[Dict]:
        """Cancel an order - ONLY if live trading is enabled."""
        if not self.live_trading_enabled:
            logger.warning("Live trading is disabled. Cancel not submitted.")
            return None
        
        logger.info(f"Cancel requested: {coin} oid={oid}")
        logger.warning("Live cancel not implemented - requires wallet setup")
        return None
    
    async def cancel_all_orders(self, coin: Optional[str] = None) -> Optional[Dict]:
        """Cancel all orders - ONLY if live trading is enabled."""
        if not self.live_trading_enabled:
            logger.warning("Live trading is disabled. Cancel-all not submitted.")
            return None
        
        logger.info(f"Cancel-all requested: coin={coin}")
        logger.warning("Live cancel-all not implemented - requires wallet setup")
        return None
