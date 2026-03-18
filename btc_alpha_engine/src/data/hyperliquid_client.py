"""Hyperliquid API client for market data and trading.

NOTE: Live trading is DISABLED by default. This client is primarily for market data.
For live trading, set LIVE_TRADING_ENABLED=true in environment and config.
"""
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx

from src.common.config import get_settings, load_data_sources_config, is_live_trading_enabled
from src.common.logging import get_logger
from src.common.types import MarketData

logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with safety checks for live trading."""
    
    def __init__(self, use_testnet: bool = True):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.use_testnet = use_testnet
        
        # Use testnet by default for safety
        if use_testnet:
            self.base_url = self.config["testnet_url"]
        else:
            self.base_url = self.config["mainnet_url"]
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        
        # Safety check: live trading disabled by default
        self.live_trading_enabled = is_live_trading_enabled()
        if self.live_trading_enabled:
            logger.warning("LIVE TRADING IS ENABLED - Use with caution!")
        else:
            logger.info("Live trading is DISABLED - running in paper/simulation mode")
        
        # Authentication (only for live trading)
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        
        if self.live_trading_enabled and not (self.private_key and self.public_key):
            logger.error("Live trading enabled but API keys not configured!")
            self.live_trading_enabled = False
    
    async def _make_request(self, endpoint: str, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                async with httpx.AsyncClient() as client:
                    if payload:
                        response = await client.post(
                            url,
                            json=payload,
                            timeout=self.timeout
                        )
                    else:
                        response = await client.get(url, timeout=self.timeout)
                    
                    response.raise_for_status()
                    return response.json()
            
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error: {e.response.status_code} - {e.response.text}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
            
            except (httpx.RequestError, httpx.TimeoutException) as e:
                logger.error(f"Request error: {str(e)}")
                if attempt == self.retry_attempts - 1:
                    raise
                await asyncio.sleep(self.retry_backoff * (2 ** attempt))
    
    async def get_candle_snapshot(self, coin: str = "BTC", interval: str = "1h",
                                 start_time: Optional[int] = None,
                                 end_time: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get candlestick/OHLC data.
        
        Args:
            coin: Trading pair (e.g., "BTC")
            interval: Time interval (e.g., "1h", "4h", "1d")
            start_time: Start timestamp in seconds
            end_time: End timestamp in seconds
        
        Returns:
            List of candle data
        """
        payload = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time,
                "endTime": end_time
            }
        }
        
        data = await self._make_request("/info", payload)
        return data if isinstance(data, list) else []
    
    async def get_all_mids(self) -> Dict[str, float]:
        """Get mid prices for all assets."""
        payload = {"type": "allMids"}
        return await self._make_request("/info", payload)
    
    async def get_orderbook(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get order book for a coin."""
        payload = {
            "type": "l2Book",
            "coin": coin
        }
        return await self._make_request("/info", payload)
    
    async def get_user_state(self, user: Optional[str] = None) -> Dict[str, Any]:
        """Get user state (positions, balances).
        
        TODO: This endpoint requires authentication for live trading.
        Currently returns mock data if not authenticated.
        """
        if not self.live_trading_enabled or not user:
            # Return mock data for paper trading
            return {
                "assetPositions": [],
                "crossMarginSummary": {
                    "accountValue": "100000.0",
                    "totalMarginUsed": "0.0"
                }
            }
        
        payload = {
            "type": "clearinghouseState",
            "user": user
        }
        return await self._make_request("/info", payload)
    
    async def place_order(self, coin: str, is_buy: bool, sz: float, 
                         limit_px: Optional[float] = None,
                         order_type: str = "Limit") -> Dict[str, Any]:
        """Place an order.
        
        WARNING: This is a LIVE trading operation!
        Only executes if live_trading_enabled is True.
        
        TODO: Implement actual order signing and submission.
        Currently returns mock response for safety.
        """
        if not self.live_trading_enabled:
            logger.warning("Order placement blocked - live trading disabled")
            return {
                "status": "mock",
                "orderId": "mock-order-id",
                "coin": coin,
                "isBuy": is_buy,
                "sz": sz,
                "limitPx": limit_px,
                "orderType": order_type
            }
        
        # TODO: Implement actual order signing with private key
        # This requires ETH-style signing which is complex
        logger.error("Live order placement not yet implemented")
        raise NotImplementedError("Live order placement requires ETH signing implementation")
    
    async def cancel_order(self, coin: str, oid: int) -> Dict[str, Any]:
        """Cancel an order.
        
        WARNING: This is a LIVE trading operation!
        Only executes if live_trading_enabled is True.
        """
        if not self.live_trading_enabled:
            logger.warning("Order cancellation blocked - live trading disabled")
            return {"status": "mock", "orderId": oid}
        
        # TODO: Implement actual cancellation
        logger.error("Live order cancellation not yet implemented")
        raise NotImplementedError("Live order cancellation requires ETH signing implementation")
    
    async def close(self):
        """Close the client (no-op for httpx)."""
        pass