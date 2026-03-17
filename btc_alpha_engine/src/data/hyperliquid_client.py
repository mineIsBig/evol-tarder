"""Hyperliquid API client for trading operations."""
from typing import Any, Dict, List, Optional
import asyncio
import json
import time
from datetime import datetime
import httpx

from src.common.config import get_settings
from src.common.types import PriceBar, Order, OrderStatus, Side, OrderType
from src.common.logging_config import get_logger


logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client for info and trading operations.
    
    Live trading is disabled by default and requires explicit configuration.
    """
    
    def __init__(self, use_testnet: bool = True):
        self.settings = get_settings().hyperliquid
        self.trading_settings = get_settings().trading
        
        # Determine which URL to use
        if use_testnet:
            self.base_url = self.settings.testnet_url
        else:
            self.base_url = self.settings.mainnet_url
        
        self.client = httpx.AsyncClient(
            timeout=self.settings.timeout,
            headers={"Content-Type": "application/json"}
        )
        
        # Check if live trading is enabled
        self.live_trading_enabled = self.trading_settings.live_trading_enabled
        self.has_auth = self.settings.private_key is not None and self.settings.public_key is not None
        
        if self.live_trading_enabled and not self.has_auth:
            logger.warning("Live trading enabled but no credentials provided. Falling back to paper mode.")
            self.live_trading_enabled = False
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def _make_request(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make a request to the Hyperliquid API."""
        url = f"{self.base_url}/{endpoint}"
        retries = 0
        
        while retries <= self.settings.retry_attempts:
            try:
                response = await self.client.post(url, json=payload)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                retries += 1
                if retries > self.settings.retry_attempts:
                    logger.error(f"Failed to fetch {url} after {retries} attempts: {e}")
                    raise
                
                backoff = self.settings.retry_backoff * (2 ** (retries - 1))
                logger.warning(f"Request failed, retrying in {backoff}s: {e}")
                await asyncio.sleep(backoff)
    
    async def get_all_mids(self) -> Dict[str, float]:
        """Get all mid prices."""
        payload = {"type": "allMids"}
        data = await self._make_request("info", payload)
        return data if isinstance(data, dict) else {}
    
    async def get_candle_snapshot(self, coin: str = "BTC", interval: str = "1h", 
                                   start_time: Optional[int] = None,
                                   end_time: Optional[int] = None) -> List[PriceBar]:
        """Get candlestick data for a coin."""
        payload = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time,
                "endTime": end_time
            }
        }
        
        data = await self._make_request("info", payload)
        
        result = []
        if isinstance(data, list):
            for item in data:
                try:
                    result.append(PriceBar(
                        timestamp=datetime.fromtimestamp(item["t"] / 1000),
                        open=float(item["o"]),
                        high=float(item["h"]),
                        low=float(item["l"]),
                        close=float(item["c"]),
                        volume=float(item["v"]),
                        symbol=coin
                    ))
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid candle data item: {e}")
        
        return result
    
    async def get_user_state(self, address: Optional[str] = None) -> Dict[str, Any]:
        """Get user state including positions and balances."""
        if address is None:
            address = self.settings.public_key
        
        if address is None:
            raise ValueError("No address provided and no public key configured")
        
        payload = {"type": "clearinghouseState", "user": address}
        return await self._make_request("info", payload)
    
    async def place_order(self, coin: str, side: Side, size: float, 
                         price: Optional[float] = None,
                         order_type: OrderType = OrderType.MARKET) -> Dict[str, Any]:
        """Place an order on Hyperliquid.
        
        WARNING: This method is disabled by default. Set LIVE_TRADING_ENABLED=true
        and provide valid credentials to enable live trading.
        """
        if not self.live_trading_enabled:
            logger.error("Attempted to place order but live trading is disabled")
            raise RuntimeError("Live trading is disabled. Set LIVE_TRADING_ENABLED=true to enable.")
        
        if not self.has_auth:
            raise RuntimeError("Cannot place order: no credentials configured")
        
        # TODO: Implement actual order signing and submission
        # This requires implementing the Hyperliquid signing protocol
        logger.warning("Live order placement not yet implemented. This is a placeholder.")
        
        # Placeholder return
        return {
            "status": "error",
            "message": "Live trading not implemented - use paper broker instead"
        }
    
    async def cancel_order(self, coin: str, oid: int) -> Dict[str, Any]:
        """Cancel an order on Hyperliquid."""
        if not self.live_trading_enabled:
            logger.error("Attempted to cancel order but live trading is disabled")
            raise RuntimeError("Live trading is disabled.")
        
        # TODO: Implement actual order cancellation
        logger.warning("Live order cancellation not yet implemented.")
        return {"status": "error", "message": "Not implemented"}
    
    async def cancel_all_orders(self, coin: Optional[str] = None) -> Dict[str, Any]:
        """Cancel all orders on Hyperliquid."""
        if not self.live_trading_enabled:
            logger.error("Attempted to cancel all orders but live trading is disabled")
            raise RuntimeError("Live trading is disabled.")
        
        # TODO: Implement actual order cancellation
        logger.warning("Live order cancellation not yet implemented.")
        return {"status": "error", "message": "Not implemented"}