"""Hyperliquid API client for price data and trading.

SAFETY NOTICE: Live trading is disabled by default. All trading operations
require explicit opt-in via configuration.
"""
import json
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData

logger = get_logger(__name__)


class HyperliquidClient:
    """Client for Hyperliquid API with safety checks for live trading."""
    
    def __init__(self, use_testnet: bool = True):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        
        # Determine which URL to use
        if use_testnet:
            self.base_url = self.config["testnet_url"]
            self.ws_url = self.config["ws_testnet"]
        else:
            self.base_url = self.config["mainnet_url"]
            self.ws_url = self.config["ws_mainnet"]
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0.0
        
        # Safety checks
        self._live_trading_enabled = self.settings.live_trading_enabled
        self._paper_mode = self.settings.paper_mode
        self._private_key = self.settings.hyperliquid_private_key
        self._public_key = self.settings.hyperliquid_public_key
        
        # Initialize HTTP client
        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
        )
        
        logger.info(
            "Hyperliquid client initialized",
            base_url=self.base_url,
            live_trading_enabled=self._live_trading_enabled,
            paper_mode=self._paper_mode,
        )
    
    def _rate_limit(self) -> None:
        """Apply rate limiting."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 10 requests per second max
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(
        self,
        endpoint: str,
        payload: Optional[Dict[str, Any]] = None,
        is_post: bool = False,
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic.
        
        Args:
            endpoint: API endpoint
            payload: Request payload
            is_post: Whether to use POST instead of GET
            
        Returns:
            JSON response
        """
        self._rate_limit()
        
        for attempt in range(self.retry_attempts):
            try:
                if is_post:
                    response = self.client.post(endpoint, json=payload)
                else:
                    response = self.client.get(endpoint, params=payload)
                
                response.raise_for_status()
                return response.json()
                
            except httpx.HTTPStatusError as e:
                logger.error(
                    "HTTP error",
                    attempt=attempt + 1,
                    status_code=e.response.status_code,
                    endpoint=endpoint,
                )
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
                
            except Exception as e:
                logger.error(
                    "Request error",
                    attempt=attempt + 1,
                    error=str(e),
                    endpoint=endpoint,
                )
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
        
        return {}
    
    def _check_live_trading_safety(self, operation: str) -> bool:
        """Check if live trading is safe to proceed.
        
        Args:
            operation: Description of the operation
            
        Returns:
            True if safe to proceed, False otherwise
        """
        if not self._live_trading_enabled:
            logger.warning(
                "Live trading blocked: feature flag disabled",
                operation=operation,
            )
            return False
        
        if self._paper_mode:
            logger.warning(
                "Live trading blocked: paper mode enabled",
                operation=operation,
            )
            return False
        
        if not self._private_key or not self._public_key:
            logger.warning(
                "Live trading blocked: missing API credentials",
                operation=operation,
            )
            return False
        
        return True
    
    def get_candles(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
    ) -> List[MarketData]:
        """Get candle/OHLCV data.
        
        Args:
            coin: Coin symbol (e.g., "BTC")
            interval: Time interval (e.g., "1h", "4h", "1d")
            start_time: Start timestamp (milliseconds)
            end_time: End timestamp (milliseconds)
            
        Returns:
            List of MarketData objects
        """
        endpoint = "/info"
        
        # Build request payload for candle data
        payload = {
            "type": "candleSnapshot",
            "coin": coin,
            "interval": interval,
        }
        
        if start_time:
            payload["startTime"] = start_time
        if end_time:
            payload["endTime"] = end_time
        
        logger.info("Fetching candles", coin=coin, interval=interval)
        
        response = self._make_request(endpoint, payload)
        
        # Parse response - Hyperliquid returns list of [timestamp, open, high, low, close, volume]
        results = []
        for candle in response:
            try:
                if isinstance(candle, list) and len(candle) >= 6:
                    market_data = MarketData(
                        timestamp=datetime.fromtimestamp(candle[0] / 1000),
                        symbol=coin,
                        open=float(candle[1]),
                        high=float(candle[2]),
                        low=float(candle[3]),
                        close=float(candle[4]),
                        volume=float(candle[5]),
                    )
                    results.append(market_data)
            except (IndexError, ValueError, TypeError) as e:
                logger.warning("Skipping invalid candle data", candle=candle, error=str(e))
                continue
        
        logger.info("Fetched candles", count=len(results))
        return results
    
    def get_market_info(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get market information for a coin.
        
        Args:
            coin: Coin symbol
            
        Returns:
            Market information dictionary
        """
        endpoint = "/info"
        payload = {
            "type": "metaAndAssetCtxs",
        }
        
        logger.info("Fetching market info", coin=coin)
        
        response = self._make_request(endpoint, payload)
        
        # Extract info for specific coin
        if isinstance(response, dict):
            universe = response.get("universe", [])
            for asset in universe:
                if asset.get("name") == coin:
                    return asset
        
        return {}
    
    def get_orderbook(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get orderbook snapshot.
        
        Args:
            coin: Coin symbol
            
        Returns:
            Orderbook data
        """
        endpoint = "/info"
        payload = {
            "type": "l2Book",
            "coin": coin,
        }
        
        logger.info("Fetching orderbook", coin=coin)
        
        return self._make_request(endpoint, payload)
    
    def get_recent_trades(self, coin: str = "BTC", limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent trades.
        
        Args:
            coin: Coin symbol
            limit: Maximum number of trades
            
        Returns:
            List of recent trades
        """
        endpoint = "/info"
        payload = {
            "type": "recentTrades",
            "coin": coin,
        }
        
        logger.info("Fetching recent trades", coin=coin, limit=limit)
        
        response = self._make_request(endpoint, payload)
        
        if isinstance(response, list):
            return response[:limit]
        return []
    
    def place_order(
        self,
        coin: str,
        side: str,
        size: float,
        price: Optional[float] = None,
        order_type: str = "limit",
    ) -> Dict[str, Any]:
        """Place an order.
        
        SAFETY: This method checks live trading safety before executing.
        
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
        if not self._check_live_trading_safety(f"place_order {coin}"):
            raise RuntimeError(
                "Live trading is not enabled. Check LIVE_TRADING_ENABLED, "
                "PAPER_MODE, and API credentials."
            )
        
        # TODO: Implement actual order signing and submission
        # This requires ETH wallet signature which is complex
        logger.warning(
            "Order placement not fully implemented - requires wallet integration",
            coin=coin,
            side=side,
            size=size,
            price=price,
            order_type=order_type,
        )
        
        # Return mock response for now
        return {
            "status": "mock_order_placed",
            "coin": coin,
            "side": side,
            "size": size,
            "price": price,
            "order_type": order_type,
            "warning": "This is a mock response. Live trading requires wallet integration.",
        }
    
    def cancel_order(self, coin: str, order_id: str) -> Dict[str, Any]:
        """Cancel an order.
        
        SAFETY: This method checks live trading safety before executing.
        
        Args:
            coin: Coin symbol
            order_id: Order ID to cancel
            
        Returns:
            Cancel response
        """
        if not self._check_live_trading_safety(f"cancel_order {coin}"):
            raise RuntimeError("Live trading is not enabled")
        
        logger.warning(
            "Order cancellation not fully implemented - requires wallet integration",
            coin=coin,
            order_id=order_id,
        )
        
        return {
            "status": "mock_order_cancelled",
            "coin": coin,
            "order_id": order_id,
            "warning": "This is a mock response. Live trading requires wallet integration.",
        }
    
    def get_positions(self, user: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get positions for a user.
        
        Args:
            user: User address (defaults to configured public key)
            
        Returns:
            List of positions
        """
        if user is None:
            user = self._public_key
        
        if not user:
            logger.warning("No user address provided for position query")
            return []
        
        endpoint = "/info"
        payload = {
            "type": "clearinghouseState",
            "user": user,
        }
        
        logger.info("Fetching positions", user=user)
        
        response = self._make_request(endpoint, payload)
        
        if isinstance(response, dict):
            return response.get("assetPositions", [])
        return []
    
    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()
        logger.info("Hyperliquid client closed")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()