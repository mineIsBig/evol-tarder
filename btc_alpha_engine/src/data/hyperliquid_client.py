"""Hyperliquid API client for market data and trading."""
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData


logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with retry logic and rate limiting."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.testnet_url = self.config["testnet_url"]
        self.mainnet_url = self.config["mainnet_url"]
        self.use_testnet = True  # Always use testnet by default for safety
        self.base_url = self.testnet_url if self.use_testnet else self.mainnet_url
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0
        
        # Check if we have credentials for live trading
        self.has_credentials = bool(self.private_key and self.public_key)
        
        # Warn if live trading is enabled but we don't have credentials
        if self.settings.live_trading_enabled and not self.has_credentials:
            logger.warning("Live trading enabled but no Hyperliquid credentials found. "
                          "Falling back to paper trading mode.")
    
    def _wait_for_rate_limit(self):
        """Wait if necessary to respect rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 100ms minimum between requests
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    async def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}{endpoint}"
        
        self._wait_for_rate_limit()
        
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "BTC-Alpha-Engine/0.1.0"
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for attempt in range(self.retry_attempts):
                try:
                    if method.upper() == "GET":
                        response = await client.get(url, headers=headers, params=data)
                    elif method.upper() == "POST":
                        response = await client.post(url, headers=headers, json=data)
                    else:
                        raise ValueError(f"Unsupported HTTP method: {method}")
                    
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
    
    async def get_candle_snapshot(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[MarketData]:
        """Get candle data snapshot."""
        endpoint = self.config["endpoints"]["candles"]
        
        # Convert interval to seconds
        interval_map = {
            "1m": 60,
            "5m": 300,
            "15m": 900,
            "1h": 3600,
            "4h": 14400,
            "1d": 86400
        }
        
        params = {
            "coin": coin,
            "interval": interval_map.get(interval, 3600),  # Default to 1h
        }
        
        if start_time:
            params["startTime"] = start_time
        if end_time:
            params["endTime"] = end_time
        
        try:
            response = await self._make_request("GET", endpoint, params)
            
            # Handle different response formats
            candles = response.get("candles", [])
            if not candles:
                candles = response.get("data", [])
            
            result = []
            for item in candles:
                try:
                    # Try different timestamp formats
                    timestamp = None
                    if "t" in item:
                        timestamp = datetime.fromtimestamp(item["t"] / 1000)
                    elif "timestamp" in item:
                        timestamp = datetime.fromtimestamp(item["timestamp"] / 1000)
                    else:
                        continue  # Skip items without timestamp
                    
                    market_data = MarketData(
                        timestamp=timestamp,
                        symbol=coin,
                        open=float(item.get("o", 0)),
                        high=float(item.get("h", 0)),
                        low=float(item.get("l", 0)),
                        close=float(item.get("c", 0)),
                        volume=float(item.get("v", 0))
                    )
                    result.append(market_data)
                except (KeyError, ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid candle data: {item}, error: {e}")
            
            return result
        except Exception as e:
            logger.error(f"Error fetching candle data: {e}")
            return []
    
    async def get_user_state(self) -> Dict[str, Any]:
        """Get user account state (paper trading fallback if no credentials)."""
        if not self.has_credentials or not self.settings.live_trading_enabled:
            # Return paper trading state
            return {
                "balance": 10000.0,  # Default paper trading balance
                "positions": [],
                "orders": [],
                "can_trade": True
            }
        
        # Live trading - get actual user state
        endpoint = self.config["endpoints"]["info"]
        try:
            data = {
                "type": "userInfo",
                "user": self.public_key
            }
            response = await self._make_request("POST", endpoint, data)
            return response
        except Exception as e:
            logger.error(f"Error fetching user state: {e}")
            # Fall back to paper trading state
            return {
                "balance": 10000.0,
                "positions": [],
                "orders": [],
                "can_trade": True
            }
    
    async def place_order(
        self,
        coin: str,
        is_buy: bool,
        sz: float,  # Size in coin units
        limit_px: Optional[float] = None,  # For limit orders
        order_type: str = "market",  # "market" or "limit"
        reduce_only: bool = False
    ) -> Dict[str, Any]:
        """Place an order (no-op if live trading disabled)."""
        # Safety check - never place real orders unless explicitly enabled
        if not self.settings.live_trading_enabled or not self.has_credentials:
            logger.info(f"Paper trading mode: Would place {order_type} order for {sz} {coin}")
            return {
                "status": "success",
                "order_id": f"paper_{int(time.time() * 1000)}",
                "response": "Paper trading simulation"
            }
        
        # Live trading
        endpoint = self.config["endpoints"]["exchange"]
        try:
            order = {
                "asset": coin,
                "isBuy": is_buy,
                "limitPx": limit_px if order_type == "limit" else None,
                "sz": sz,
                "reduceOnly": reduce_only,
                "orderType": order_type
            }
            
            data = {
                "type": "order",
                "grouping": "na",
                "orders": [order],
                "nonce": int(time.time() * 1000),
                "signature": ""  # Would need actual signature implementation
            }
            
            response = await self._make_request("POST", endpoint, data)
            return response
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def cancel_order(self, coin: str, oid: str) -> Dict[str, Any]:
        """Cancel an order (no-op if live trading disabled)."""
        # Safety check - never cancel real orders unless explicitly enabled
        if not self.settings.live_trading_enabled or not self.has_credentials:
            logger.info(f"Paper trading mode: Would cancel order {oid} for {coin}")
            return {
                "status": "success",
                "response": "Paper trading simulation"
            }
        
        # Live trading
        endpoint = self.config["endpoints"]["exchange"]
        try:
            data = {
                "type": "cancel",
                "coin": coin,
                "oid": oid
            }
            
            response = await self._make_request("POST", endpoint, data)
            return response
        except Exception as e:
            logger.error(f"Error cancelling order: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def close(self):
        """Close the HTTP client."""
        pass  # Async client closes automatically