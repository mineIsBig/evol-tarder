import time
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx
from pydantic import BaseModel, Field

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData


class HyperliquidCandle(BaseModel):
    """Hyperliquid candle data."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class HyperliquidClient:
    """Client for Hyperliquid API.
    
    NOTE: Live trading is DISABLED by default. This client provides
    market data access and paper trading capabilities. Live order
    submission requires explicit configuration.
    """
    
    def __init__(self, use_testnet: bool = True):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.logger = get_logger("HyperliquidClient")
        
        # Use testnet by default for safety
        self.base_url = (
            self.config["testnet_url"] if use_testnet 
            else self.config["mainnet_url"]
        )
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Initialize HTTP client
        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
        )
        
        # Check if live trading is enabled
        self.live_trading_enabled = (
            self.settings.live_trading_enabled and 
            not self.settings.paper_mode and
            self.settings.hyperliquid_private_key != "" and
            self.settings.hyperliquid_public_key != ""
        )
        
        if self.live_trading_enabled:
            self.logger.warning("LIVE TRADING IS ENABLED - Use with caution!")
        else:
            self.logger.info("Live trading is DISABLED - running in paper mode")
    
    def _rate_limit(self) -> None:
        """Apply rate limiting."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 10 requests per second max
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make API request with retry logic."""
        self._rate_limit()
        
        for attempt in range(self.retry_attempts):
            try:
                response = self.client.post(
                    endpoint,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()
                return response.json()
            
            except httpx.HTTPStatusError as e:
                self.logger.error(f"HTTP error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
            
            except Exception as e:
                self.logger.error(f"Error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
    
    def get_candles(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[HyperliquidCandle]:
        """Get candle data from Hyperliquid.
        
        Args:
            coin: Coin symbol (e.g., "BTC")
            interval: Candle interval (e.g., "1h", "1d")
            start_time: Start time in milliseconds
            end_time: End time in milliseconds
        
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
        
        response = self._make_request("/info", payload)
        
        candles = []
        for item in response:
            try:
                candle = HyperliquidCandle(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"])
                )
                candles.append(candle)
            except (KeyError, ValueError) as e:
                self.logger.warning(f"Skipping invalid candle data: {item}, error: {e}")
        
        return candles
    
    def get_market_data(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get current market data for a coin."""
        payload = {
            "type": "metaAndAssetCtxs"
        }
        
        response = self._make_request("/info", payload)
        
        # Parse response to find the coin
        # Response format: [meta, asset_contexts]
        if len(response) < 2:
            return {}
        
        meta = response[0]
        asset_contexts = response[1]
        
        # Find the coin in universe
        universe = meta.get("universe", [])
        coin_idx = None
        for idx, asset in enumerate(universe):
            if asset.get("name") == coin:
                coin_idx = idx
                break
        
        if coin_idx is None or coin_idx >= len(asset_contexts):
            return {}
        
        return asset_contexts[coin_idx]
    
    def get_order_book(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get order book for a coin."""
        payload = {
            "type": "l2Book",
            "coin": coin
        }
        
        return self._make_request("/info", payload)
    
    def place_order(
        self,
        coin: str,
        side: str,  # "B" for buy, "S" for sell
        size: float,
        price: Optional[float] = None,
        order_type: str = "Limit"  # "Limit" or "Market"
    ) -> Dict[str, Any]:
        """Place an order on Hyperliquid.
        
        WARNING: This method is DISABLED by default. Live trading must be
        explicitly enabled via configuration.
        
        TODO: Implement actual order signing and submission when live trading
        is enabled. For now, this returns a mock response.
        """
        if not self.live_trading_enabled:
            self.logger.warning(
                "Order placement blocked: Live trading is disabled. "
                "Set LIVE_TRADING_ENABLED=true and configure API keys to enable."
            )
            return {
                "status": "blocked",
                "reason": "live_trading_disabled",
                "message": "Order was not submitted - live trading is disabled"
            }
        
        # TODO: Implement actual order signing and submission
        # This requires:
        # 1. EIP-712 signature generation
        # 2. Private key management
        # 3. Order nonce management
        # 4. Proper error handling
        
        self.logger.error("Live order submission not yet implemented")
        raise NotImplementedError(
            "Live order submission is not yet implemented. "
            "Please use paper trading mode for testing."
        )
    
    def cancel_order(self, coin: str, order_id: str) -> Dict[str, Any]:
        """Cancel an order on Hyperliquid.
        
        WARNING: This method is DISABLED by default.
        """
        if not self.live_trading_enabled:
            self.logger.warning("Order cancellation blocked: Live trading is disabled")
            return {
                "status": "blocked",
                "reason": "live_trading_disabled"
            }
        
        raise NotImplementedError("Live order cancellation not yet implemented")
    
    def cancel_all_orders(self, coin: Optional[str] = None) -> Dict[str, Any]:
        """Cancel all orders on Hyperliquid.
        
        WARNING: This method is DISABLED by default.
        """
        if not self.live_trading_enabled:
            self.logger.warning("Cancel all orders blocked: Live trading is disabled")
            return {
                "status": "blocked",
                "reason": "live_trading_disabled"
            }
        
        raise NotImplementedError("Live order cancellation not yet implemented")
    
    def get_positions(self, user: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get positions for a user.
        
        If user is not provided, uses the configured public key.
        """
        if user is None:
            user = self.settings.hyperliquid_public_key
        
        if not user:
            return []
        
        payload = {
            "type": "clearinghouseState",
            "user": user
        }
        
        response = self._make_request("/info", payload)
        return response.get("assetPositions", [])
    
    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()
