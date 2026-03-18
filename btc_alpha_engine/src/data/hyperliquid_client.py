"""Hyperliquid API client for market data and trading."""
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx
import pandas as pd
from pydantic import BaseModel

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData, Order, Position, Fill

logger = get_logger(__name__)


class HyperliquidClient:
    """Client for Hyperliquid API with rate limiting and retry logic."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.logger = get_logger("HyperliquidClient")
        self.testnet_url = self.config["testnet_url"]
        self.mainnet_url = self.config["mainnet_url"]
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Determine if we're using testnet or mainnet
        self.use_testnet = self.settings.paper_mode
        self.base_url = self.testnet_url if self.use_testnet else self.mainnet_url
        
        # Initialize HTTP client
        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
        )
        
        # Check if live trading is enabled
        self.live_trading_enabled = self.settings.live_trading_enabled
        
        # API keys (only used for live trading)
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
    
    def _rate_limit(self) -> None:
        """Apply rate limiting."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 100ms minimum between requests
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            self.logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, endpoint: str, params: Dict[str, Any], method: str = "GET") -> Dict[str, Any]:
        """Make API request with retry logic."""
        self._rate_limit()
        
        for attempt in range(self.retry_attempts):
            try:
                if method == "GET":
                    response = self.client.get(endpoint, params=params)
                else:
                    response = self.client.post(endpoint, json=params)
                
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
    
    def get_candle_snapshot(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[MarketData]:
        """Get candle snapshot data."""
        endpoint = "/info"
        params = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time,
                "endTime": end_time
            }
        }
        
        response = self._make_request(endpoint, params, method="POST")
        candles = response.get("candles", [])
        
        result = []
        for candle in candles:
            try:
                market_data = MarketData(
                    timestamp=datetime.fromtimestamp(candle["t"] / 1000),
                    symbol=coin,
                    open=float(candle["o"]),
                    high=float(candle["h"]),
                    low=float(candle["l"]),
                    close=float(candle["c"]),
                    volume=float(candle["v"]),
                    quote_volume=float(candle.get("n", 0)),
                    trades=int(candle.get("trades", 0))
                )
                result.append(market_data)
            except (KeyError, ValueError) as e:
                self.logger.warning(f"Skipping invalid candle data: {candle}, error: {e}")
        
        return result
    
    def get_user_state(self) -> Dict[str, Any]:
        """Get user state (account info, positions, etc.).
        
        Returns:
            Dict with account info, positions, and open orders.
        """
        if not self.live_trading_enabled:
            self.logger.info("Live trading disabled, returning mock user state")
            return self._get_mock_user_state()
        
        if not self.private_key or not self.public_key:
            self.logger.warning("No API keys configured, returning mock user state")
            return self._get_mock_user_state()
        
        endpoint = "/info"
        params = {
            "type": "clearinghouseState",
            "user": self.public_key
        }
        
        try:
            response = self._make_request(endpoint, params, method="POST")
            return response
        except Exception as e:
            self.logger.error(f"Error getting user state: {e}")
            return self._get_mock_user_state()
    
    def _get_mock_user_state(self) -> Dict[str, Any]:
        """Get mock user state for paper trading."""
        return {
            "balances": [
                {
                    "coin": "USDC",
                    "hold": 0.0,
                    "total": 10000.0  # Mock $10,000 balance
                }
            ],
            "assetPositions": [],
            "marginSummary": {
                "accountValue": 10000.0,
                "totalMarginUsed": 0.0,
                "totalNtlPos": 0.0,
                "totalRawUsd": 10000.0
            },
            "time": int(datetime.utcnow().timestamp() * 1000)
        }
    
    def place_order(
        self,
        coin: str,
        is_buy: bool,
        sz: float,
        limit_px: Optional[float] = None,
        order_type: str = "Limit",
        reduce_only: bool = False
    ) -> Dict[str, Any]:
        """Place an order.
        
        Args:
            coin: The coin to trade (e.g., "BTC")
            is_buy: True for buy, False for sell
            sz: Size of the order
            limit_px: Limit price (None for market order)
            order_type: Order type ("Limit", "Market", etc.)
            reduce_only: Whether this is a reduce-only order
            
        Returns:
            Dict with order response
        """
        if not self.live_trading_enabled:
            self.logger.info("Live trading disabled, returning mock order response")
            return self._get_mock_order_response(coin, is_buy, sz, limit_px)
        
        if not self.private_key or not self.public_key:
            self.logger.warning("No API keys configured, returning mock order response")
            return self._get_mock_order_response(coin, is_buy, sz, limit_px)
        
        # TODO: Implement actual order placement with proper signature
        # This is a simplified version - in practice, you'd need to sign the request
        # with the private key according to Hyperliquid's API specification
        
        endpoint = "/exchange"
        params = {
            "action": {
                "type": "order",
                "orders": [{
                    "asset": 0,  # BTC is asset 0 on Hyperliquid
                    "isBuy": is_buy,
                    "limitPx": limit_px or 0,  # 0 for market orders
                    "sz": sz,
                    "reduceOnly": reduce_only,
                    "orderType": {"limit": {"tif": "Gtc"}} if order_type == "Limit" else {"market": {}}
                }]
            }
        }
        
        try:
            response = self._make_request(endpoint, params, method="POST")
            return response
        except Exception as e:
            self.logger.error(f"Error placing order: {e}")
            return self._get_mock_order_response(coin, is_buy, sz, limit_px)
    
    def _get_mock_order_response(self, coin: str, is_buy: bool, sz: float, limit_px: Optional[float]) -> Dict[str, Any]:
        """Get mock order response for paper trading."""
        return {
            "status": "ok",
            "response": {
                "type": "order",
                "data": {
                    "statuses": [{
                        "filled": {
                            "oid": 123456789,
                            "order": {
                                "coin": coin,
                                "side": "B" if is_buy else "S",
                                "sz": sz,
                                "px": limit_px or 50000.0,  # Mock price
                                "orderType": "Limit",
                                "reduceOnly": False,
                                "timestamp": int(datetime.utcnow().timestamp() * 1000)
                            }
                        }
                    }]
                }
            }
        }
    
    def cancel_order(self, coin: str, oid: int) -> Dict[str, Any]:
        """Cancel an order.
        
        Args:
            coin: The coin of the order
            oid: The order ID to cancel
            
        Returns:
            Dict with cancel response
        """
        if not self.live_trading_enabled:
            self.logger.info("Live trading disabled, returning mock cancel response")
            return self._get_mock_cancel_response(oid)
        
        if not self.private_key or not self.public_key:
            self.logger.warning("No API keys configured, returning mock cancel response")
            return self._get_mock_cancel_response(oid)
        
        # TODO: Implement actual order cancellation with proper signature
        
        endpoint = "/exchange"
        params = {
            "action": {
                "type": "cancel",
                "cancels": [{
                    "asset": 0,  # BTC is asset 0 on Hyperliquid
                    "oid": oid
                }]
            }
        }
        
        try:
            response = self._make_request(endpoint, params, method="POST")
            return response
        except Exception as e:
            self.logger.error(f"Error canceling order: {e}")
            return self._get_mock_cancel_response(oid)
    
    def _get_mock_cancel_response(self, oid: int) -> Dict[str, Any]:
        """Get mock cancel response for paper trading."""
        return {
            "status": "ok",
            "response": {
                "type": "cancel",
                "data": {
                    "statuses": ["success"]
                }
            }
        }
    
    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()
