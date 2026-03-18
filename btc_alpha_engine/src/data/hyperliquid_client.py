"""Hyperliquid API client for price data and trading."""
import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData

logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client for market data and trading.
    
    NOTE: Live trading is DISABLED by default. Set LIVE_TRADING_ENABLED=true in .env to enable.
    Always use paper mode first for testing.
    """
    
    def __init__(self, use_testnet: bool = True):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        
        # Select URL based on testnet/mainnet
        if use_testnet:
            self.base_url = self.config["testnet_url"]
            logger.info("Using Hyperliquid testnet")
        else:
            self.base_url = self.config["mainnet_url"]
            logger.info("Using Hyperliquid mainnet")
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        
        # API credentials (only needed for trading)
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        
        # Feature flags
        self.live_trading_enabled = self.settings.live_trading_enabled
        self.paper_mode = self.settings.paper_mode
        
        if self.live_trading_enabled:
            logger.warning("LIVE TRADING IS ENABLED - Use with caution!")
        else:
            logger.info("Live trading is DISABLED - running in paper mode")
    
    def _make_request(self, endpoint: str, payload: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make HTTP POST request to Hyperliquid API."""
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                response = httpx.post(
                    url,
                    json=payload or {},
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
    
    def get_all_mids(self) -> Dict[str, float]:
        """Get mid prices for all assets.
        
        Returns:
            Dictionary mapping asset symbols to mid prices
        """
        payload = {"type": "allMids"}
        data = self._make_request("info", payload)
        
        mids = {}
        for item in data:
            if isinstance(item, dict) and "coin" in item and "mid" in item:
                mids[item["coin"]] = float(item["mid"])
        
        return mids
    
    def get_candle_snapshot(self, coin: str = "BTC", interval: str = "1h",
                           start_time: Optional[int] = None,
                           end_time: Optional[int] = None) -> List[MarketData]:
        """Get candle data for a specific coin.
        
        Args:
            coin: Coin symbol (e.g., "BTC")
            interval: Candle interval ("1m", "5m", "15m", "1h", "4h", "1d")
            start_time: Start timestamp (seconds)
            end_time: End timestamp (seconds)
        
        Returns:
            List of MarketData objects
        """
        payload = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time or int((datetime.utcnow().timestamp() - 86400)),
                "endTime": end_time or int(datetime.utcnow().timestamp())
            }
        }
        
        data = self._make_request("info", payload)
        
        candles = []
        for item in data:
            if isinstance(item, dict):
                candles.append(MarketData(
                    timestamp=datetime.fromtimestamp(item.get("t", 0) / 1000),
                    symbol=coin,
                    open=float(item.get("o", 0)),
                    high=float(item.get("h", 0)),
                    low=float(item.get("l", 0)),
                    close=float(item.get("c", 0)),
                    volume=float(item.get("v", 0))
                ))
        
        return candles
    
    def get_orderbook(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get L2 orderbook for a coin.
        
        Args:
            coin: Coin symbol
        
        Returns:
            Orderbook data with bids and asks
        """
        payload = {
            "type": "l2Book",
            "coin": coin
        }
        
        return self._make_request("info", payload)
    
    def get_user_state(self, address: Optional[str] = None) -> Dict[str, Any]:
        """Get user state including positions and balances.
        
        Args:
            address: User address (defaults to configured public key)
        
        Returns:
            User state data
        """
        addr = address or self.public_key
        if not addr:
            raise ValueError("No address provided and no public key configured")
        
        payload = {
            "type": "clearinghouseState",
            "user": addr
        }
        
        return self._make_request("info", payload)
    
    def place_order(self, coin: str, side: str, size: float, 
                   price: Optional[float] = None,
                   order_type: str = "limit") -> Dict[str, Any]:
        """Place an order on Hyperliquid.
        
        WARNING: This requires authentication and LIVE_TRADING_ENABLED=true.
        
        Args:
            coin: Coin symbol
            side: "B" for buy, "S" for sell
            size: Order size
            price: Limit price (None for market orders)
            order_type: "limit" or "market"
        
        Returns:
            Order response
        
        Raises:
            RuntimeError: If live trading is not enabled
        """
        if not self.live_trading_enabled:
            raise RuntimeError(
                "Live trading is disabled. Set LIVE_TRADING_ENABLED=true to enable. "
                "Use paper trading for testing first!"
            )
        
        if not self.private_key or not self.public_key:
            raise RuntimeError("Hyperliquid API credentials not configured")
        
        # TODO: Implement actual order signing and submission
        # This requires wallet integration which is beyond scope for v1
        # For now, return a mock response
        logger.warning("Live order submission not fully implemented - returning mock response")
        
        return {
            "status": "mock_order_placed",
            "coin": coin,
            "side": side,
            "size": size,
            "price": price,
            "order_type": order_type
        }
    
    def cancel_order(self, coin: str, oid: int) -> Dict[str, Any]:
        """Cancel an order.
        
        WARNING: Requires authentication and LIVE_TRADING_ENABLED=true.
        
        Args:
            coin: Coin symbol
            oid: Order ID
        
        Returns:
            Cancel response
        """
        if not self.live_trading_enabled:
            raise RuntimeError("Live trading is disabled")
        
        # TODO: Implement actual cancel
        logger.warning("Live order cancellation not fully implemented")
        
        return {"status": "mock_cancelled", "oid": oid}
    
    def cancel_all_orders(self, coin: Optional[str] = None) -> Dict[str, Any]:
        """Cancel all orders.
        
        WARNING: Requires authentication and LIVE_TRADING_ENABLED=true.
        
        Args:
            coin: Optional coin to filter by
        
        Returns:
            Cancel response
        """
        if not self.live_trading_enabled:
            raise RuntimeError("Live trading is disabled")
        
        # TODO: Implement actual cancel all
        logger.warning("Live order cancellation not fully implemented")
        
        return {"status": "mock_cancel_all", "coin": coin}
    
    def close(self):
        """Close the client (no-op for sync client)."""
        pass
