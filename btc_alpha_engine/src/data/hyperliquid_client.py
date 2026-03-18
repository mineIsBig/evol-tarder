"""Hyperliquid API client for price data and trading.

NOTE: Live trading is disabled by default. This client provides both
market data access and trading capabilities, but trading operations
require explicit configuration and feature flags.

Official API documentation: https://hyperliquid.gitbook.io/hyperliquid-docs
"""
import time
import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from decimal import Decimal
import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData, Order, Fill, Position

logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with safety checks for live trading.
    
    This client is designed to be safe by default:
    - Live trading is disabled unless explicitly enabled
    - All trading operations check feature flags before execution
    - Paper trading mode is available for testing
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        
        # Determine which URL to use
        if self.settings.live_trading_enabled and not self.settings.paper_mode:
            self.base_url = self.config["mainnet_url"]
            logger.warning("Using Hyperliquid MAINNET - LIVE TRADING ENABLED")
        else:
            self.base_url = self.config["testnet_url"]
            logger.info("Using Hyperliquid TESTNET - Paper/Safe mode")
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        
        # Authentication (only needed for trading)
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        
        self.headers = {
            "User-Agent": "BTC-Alpha-Engine/0.1.0",
            "Content-Type": "application/json"
        }
    
    def _make_request(self, endpoint: str, payload: Optional[Dict] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                if payload:
                    response = httpx.post(
                        url,
                        headers=self.headers,
                        json=payload,
                        timeout=self.timeout
                    )
                else:
                    response = httpx.get(
                        url,
                        headers=self.headers,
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
    
    def get_candle_snapshot(self, coin: str = "BTC", interval: str = "1h",
                           start_time: Optional[int] = None,
                           end_time: Optional[int] = None) -> List[MarketData]:
        """Get candlestick/OHLCV data.
        
        Args:
            coin: Coin symbol (e.g., "BTC")
            interval: Time interval (e.g., "1m", "5m", "1h", "4h", "1d")
            start_time: Start timestamp in seconds
            end_time: End timestamp in seconds
            
        Returns:
            List of MarketData objects
        """
        payload = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval
            }
        }
        
        if start_time:
            payload["req"]["startTime"] = start_time * 1000  # Convert to milliseconds
        if end_time:
            payload["req"]["endTime"] = end_time * 1000
        
        try:
            data = self._make_request("/info", payload)
            
            candles = []
            for item in data:
                candles.append(MarketData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=coin,
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"]),
                    quote_volume=float(item.get("n", 0)),
                    trades=item.get("trades", 0)
                ))
            
            logger.info(f"Retrieved {len(candles)} candle records for {coin}")
            return candles
        
        except Exception as e:
            logger.error(f"Failed to get candle data: {str(e)}")
            return []
    
    def get_orderbook(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get L2 orderbook snapshot.
        
        Args:
            coin: Coin symbol
            
        Returns:
            Orderbook data with bids and asks
        """
        payload = {
            "type": "l2Book",
            "coin": coin
        }
        
        try:
            data = self._make_request("/info", payload)
            logger.info(f"Retrieved orderbook for {coin}")
            return data
        except Exception as e:
            logger.error(f"Failed to get orderbook: {str(e)}")
            return {}
    
    def get_mark_price(self, coin: str = "BTC") -> Optional[float]:
        """Get current mark price.
        
        Args:
            coin: Coin symbol
            
        Returns:
            Current mark price or None if error
        """
        payload = {
            "type": "allMids"
        }
        
        try:
            data = self._make_request("/info", payload)
            price = data.get(coin)
            return float(price) if price else None
        except Exception as e:
            logger.error(f"Failed to get mark price: {str(e)}")
            return None
    
    def get_funding_rate(self, coin: str = "BTC") -> Optional[float]:
        """Get current funding rate.
        
        Args:
            coin: Coin symbol
            
        Returns:
            Current funding rate or None if error
        """
        payload = {
            "type": "fundingRates",
            "coin": coin
        }
        
        try:
            data = self._make_request("/info", payload)
            if data and len(data) > 0:
                return float(data[0].get("fundingRate", 0))
            return None
        except Exception as e:
            logger.error(f"Failed to get funding rate: {str(e)}")
            return None
    
    def get_open_interest(self, coin: str = "BTC") -> Optional[float]:
        """Get open interest.
        
        Args:
            coin: Coin symbol
            
        Returns:
            Open interest or None if error
        """
        payload = {
            "type": "openInterest",
            "coin": coin
        }
        
        try:
            data = self._make_request("/info", payload)
            return float(data) if data else None
        except Exception as e:
            logger.error(f"Failed to get open interest: {str(e)}")
            return None
    
    def _check_trading_enabled(self) -> bool:
        """Check if live trading is enabled.
        
        Returns:
            True if trading is allowed, False otherwise
        """
        if not self.settings.live_trading_enabled:
            logger.warning("Live trading is disabled in settings")
            return False
        
        if self.settings.paper_mode:
            logger.warning("Paper mode is enabled - trading operations will be simulated")
            return False
        
        if not self.private_key or not self.public_key:
            logger.error("Trading credentials not configured")
            return False
        
        return True
    
    def place_order(self, coin: str, side: str, size: Decimal, 
                    order_type: str = "market", price: Optional[Decimal] = None,
                    reduce_only: bool = False) -> Optional[Dict]:
        """Place an order.
        
        WARNING: This function checks feature flags before executing.
        If live trading is not enabled, it will log and return None.
        
        Args:
            coin: Coin symbol
            side: "buy" or "sell"
            size: Order size
            order_type: "market" or "limit"
            price: Limit price (required for limit orders)
            reduce_only: Whether order should only reduce position
            
        Returns:
            Order response or None if trading disabled/error
        """
        if not self._check_trading_enabled():
            logger.info(f"PAPER TRADE: {side} {size} {coin} @ {order_type}")
            return {
                "status": "paper_trade",
                "coin": coin,
                "side": side,
                "size": str(size),
                "order_type": order_type,
                "price": str(price) if price else None
            }
        
        # TODO: Implement actual order signing and submission
        # This requires ETH wallet integration and signature generation
        # Per Hyperliquid docs: https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/execute
        logger.error("Live order submission not yet implemented - requires wallet integration")
        return None
    
    def cancel_order(self, coin: str, order_id: str) -> bool:
        """Cancel an order.
        
        Args:
            coin: Coin symbol
            order_id: Order ID to cancel
            
        Returns:
            True if successful, False otherwise
        """
        if not self._check_trading_enabled():
            logger.info(f"PAPER TRADE: Cancel order {order_id} for {coin}")
            return True
        
        logger.error("Live order cancellation not yet implemented")
        return False
    
    def cancel_all_orders(self, coin: Optional[str] = None) -> bool:
        """Cancel all orders.
        
        Args:
            coin: Optional coin symbol to filter by
            
        Returns:
            True if successful, False otherwise
        """
        if not self._check_trading_enabled():
            logger.info(f"PAPER TRADE: Cancel all orders for {coin or 'all coins'}")
            return True
        
        logger.error("Live cancel all not yet implemented")
        return False
    
    def get_positions(self, coin: Optional[str] = None) -> List[Position]:
        """Get current positions.
        
        Args:
            coin: Optional coin symbol to filter by
            
        Returns:
            List of Position objects
        """
        if not self.public_key:
            logger.warning("No public key configured - cannot fetch positions")
            return []
        
        payload = {
            "type": "clearinghouseState",
            "user": self.public_key
        }
        
        try:
            data = self._make_request("/info", payload)
            positions = []
            
            for pos_data in data.get("assetPositions", []):
                pos = pos_data.get("position", {})
                pos_coin = pos.get("coin", "")
                
                if coin and pos_coin != coin:
                    continue
                
                positions.append(Position(
                    timestamp=datetime.utcnow(),
                    symbol=pos_coin,
                    side="long" if float(pos.get("szi", 0)) > 0 else "short",
                    quantity=Decimal(str(abs(float(pos.get("szi", 0))))),
                    entry_price=Decimal(str(pos.get("entryPx", 0))),
                    unrealized_pnl=Decimal(str(pos.get("unrealizedPnl", 0))),
                    leverage=Decimal(str(pos.get("leverage", {}).get("value", 1)))
                ))
            
            return positions
        
        except Exception as e:
            logger.error(f"Failed to get positions: {str(e)}")
            return []
    
    def get_account_value(self) -> Optional[Decimal]:
        """Get total account value.
        
        Returns:
            Account value or None if error
        """
        if not self.public_key:
            logger.warning("No public key configured")
            return None
        
        payload = {
            "type": "clearinghouseState",
            "user": self.public_key
        }
        
        try:
            data = self._make_request("/info", payload)
            return Decimal(str(data.get("marginSummary", {}).get("accountValue", 0)))
        except Exception as e:
            logger.error(f"Failed to get account value: {str(e)}")
            return None
    
    def close(self) -> None:
        """Close the client and cleanup resources."""
        logger.info("Hyperliquid client closed")