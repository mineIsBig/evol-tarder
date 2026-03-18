"""Hyperliquid API client for market data and trading.

NOTE: Live trading is DISABLED by default. This client supports:
1. Market data retrieval (always available)
2. Paper trading simulation (default mode)
3. Live trading (requires explicit feature flag enablement)

TODO: Verify exact Hyperliquid API endpoints and payloads from official docs
before enabling live trading.
"""
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple

import httpx

from src.common.config import get_settings, load_data_sources_config, is_live_trading_enabled
from src.common.logging import get_logger
from src.common.types import MarketData, Order, Fill, Side, OrderType, OrderStatus

logger = get_logger(__name__)


class HyperliquidClient:
    """Hyperliquid API client with paper trading support."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.live_trading_enabled = is_live_trading_enabled()
        
        # Use testnet by default, mainnet only if live trading enabled
        if self.live_trading_enabled:
            self.base_url = self.settings.hyperliquid_mainnet_url
            logger.warning("LIVE TRADING ENABLED - Using mainnet")
        else:
            self.base_url = self.settings.hyperliquid_testnet_url
            logger.info("Live trading disabled - using testnet/paper mode")
        
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        self.last_request_time = 0.0
        
        # Authentication (only for live trading)
        self.private_key = self.settings.hyperliquid_private_key
        self.public_key = self.settings.hyperliquid_public_key
        
        self.client = httpx.Client(timeout=self.timeout)
        
        # Paper trading state
        self._paper_orders: Dict[str, Order] = {}
        self._paper_fills: Dict[str, List[Fill]] = {}
        self._paper_order_counter = 0
    
    def _wait_for_rate_limit(self) -> None:
        """Wait if necessary to respect rate limits."""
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
        method: str = "GET",
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                if method.upper() == "GET":
                    response = self.client.get(url, params=params, timeout=self.timeout)
                else:
                    response = self.client.post(url, json=json_data, timeout=self.timeout)
                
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
    
    def get_candle_snapshot(
        self,
        coin: str = "BTC",
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: int = 500
    ) -> List[MarketData]:
        """Get candle/OHLCV data.
        
        Args:
            coin: Coin symbol (e.g., "BTC")
            interval: Candle interval (e.g., "1h", "4h", "1d")
            start_time: Start timestamp (seconds)
            end_time: End timestamp (seconds)
            limit: Maximum number of candles
            
        Returns:
            List of MarketData objects
        """
        params: Dict[str, Any] = {
            "coin": coin,
            "interval": interval,
            "limit": limit
        }
        
        if start_time:
            params["startTime"] = start_time * 1000  # Convert to milliseconds
        if end_time:
            params["endTime"] = end_time * 1000
        
        try:
            data = self._make_request(
                self.config["endpoints"]["candles"],
                params=params
            )
            
            candles = []
            for item in data.get("data", []):
                candles.append(MarketData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=coin,
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"]),
                    quote_volume=float(item.get("n", 0)),
                    trades=int(item.get("trades", 0))
                ))
            
            logger.info(f"Retrieved {len(candles)} candles for {coin}")
            return candles
            
        except Exception as e:
            logger.error(f"Failed to fetch candles: {e}")
            return []
    
    def get_market_info(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get market information for a coin.
        
        Args:
            coin: Coin symbol
            
        Returns:
            Market info dictionary
        """
        try:
            data = self._make_request(
                self.config["endpoints"]["info"],
                params={"coin": coin}
            )
            return data
        except Exception as e:
            logger.error(f"Failed to fetch market info: {e}")
            return {}
    
    def _generate_paper_order_id(self) -> str:
        """Generate a unique paper order ID."""
        self._paper_order_counter += 1
        return f"PAPER_{int(time.time())}_{self._paper_order_counter}"
    
    def submit_order(
        self,
        symbol: str,
        side: Side,
        quantity: float,
        order_type: OrderType = OrderType.MARKET,
        price: Optional[float] = None,
        stop_price: Optional[float] = None
    ) -> Order:
        """Submit an order (paper or live based on configuration).
        
        Args:
            symbol: Trading symbol
            side: Buy or sell
            quantity: Order quantity
            order_type: Market, limit, etc.
            price: Limit price (for limit orders)
            stop_price: Stop price (for stop orders)
            
        Returns:
            Order object
        """
        if self.live_trading_enabled:
            return self._submit_live_order(
                symbol, side, quantity, order_type, price, stop_price
            )
        else:
            return self._submit_paper_order(
                symbol, side, quantity, order_type, price, stop_price
            )
    
    def _submit_paper_order(
        self,
        symbol: str,
        side: Side,
        quantity: float,
        order_type: OrderType,
        price: Optional[float],
        stop_price: Optional[float]
    ) -> Order:
        """Submit a paper/simulated order.
        
        In paper mode, orders are immediately filled at current market price.
        """
        order_id = self._generate_paper_order_id()
        timestamp = datetime.utcnow()
        
        # Get current market price for fill
        candles = self.get_candle_snapshot(coin=symbol, interval="1h", limit=1)
        if not candles:
            raise ValueError(f"Cannot get market price for {symbol}")
        
        fill_price = candles[0].close
        
        # Create order
        order = Order(
            order_id=order_id,
            timestamp=timestamp,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            status=OrderStatus.FILLED,
            filled_quantity=quantity,
            avg_fill_price=fill_price,
            commission=quantity * fill_price * 0.0005  # 5 bps commission
        )
        
        # Create fill
        fill = Fill(
            fill_id=f"{order_id}_FILL_1",
            order_id=order_id,
            timestamp=timestamp,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=fill_price,
            commission=order.commission
        )
        
        # Store paper state
        self._paper_orders[order_id] = order
        self._paper_fills[order_id] = [fill]
        
        logger.info(
            f"Paper order filled: {order_id} {side.value} {quantity} {symbol} @ {fill_price}"
        )
        
        return order
    
    def _submit_live_order(
        self,
        symbol: str,
        side: Side,
        quantity: float,
        order_type: OrderType,
        price: Optional[float],
        stop_price: Optional[float]
    ) -> Order:
        """Submit a live order to Hyperliquid.
        
        TODO: Implement actual Hyperliquid order submission
        This requires authentication and proper payload formatting.
        
        WARNING: This is a placeholder. Do not use without verifying
        against official Hyperliquid API documentation.
        """
        if not self.private_key or not self.public_key:
            raise ValueError("Live trading requires private_key and public_key")
        
        # TODO: Implement actual order submission
        # This is a placeholder that will raise NotImplementedError
        raise NotImplementedError(
            "Live order submission not yet implemented. "
            "Please verify API documentation before enabling. "
            "Use paper mode for testing."
        )
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order.
        
        Args:
            order_id: Order to cancel
            
        Returns:
            True if cancelled, False otherwise
        """
        if not self.live_trading_enabled:
            # Paper mode - just mark as cancelled
            if order_id in self._paper_orders:
                order = self._paper_orders[order_id]
                if order.status in [OrderStatus.PENDING, OrderStatus.OPEN]:
                    order.status = OrderStatus.CANCELLED
                    logger.info(f"Paper order cancelled: {order_id}")
                    return True
            return False
        else:
            # TODO: Implement live cancel
            raise NotImplementedError("Live order cancellation not yet implemented")
    
    def cancel_all_orders(self, symbol: Optional[str] = None) -> int:
        """Cancel all orders.
        
        Args:
            symbol: Optional symbol filter
            
        Returns:
            Number of orders cancelled
        """
        if not self.live_trading_enabled:
            cancelled = 0
            for order_id, order in self._paper_orders.items():
                if symbol and order.symbol != symbol:
                    continue
                if order.status in [OrderStatus.PENDING, OrderStatus.OPEN]:
                    order.status = OrderStatus.CANCELLED
                    cancelled += 1
            logger.info(f"Cancelled {cancelled} paper orders")
            return cancelled
        else:
            # TODO: Implement live cancel all
            raise NotImplementedError("Live order cancellation not yet implemented")
    
    def get_order_status(self, order_id: str) -> Optional[Order]:
        """Get order status.
        
        Args:
            order_id: Order ID
            
        Returns:
            Order object or None
        """
        if not self.live_trading_enabled:
            return self._paper_orders.get(order_id)
        else:
            # TODO: Implement live order status
            raise NotImplementedError("Live order status not yet implemented")
    
    def get_fills(self, order_id: str) -> List[Fill]:
        """Get fills for an order.
        
        Args:
            order_id: Order ID
            
        Returns:
            List of fills
        """
        if not self.live_trading_enabled:
            return self._paper_fills.get(order_id, [])
        else:
            # TODO: Implement live fills
            raise NotImplementedError("Live fills not yet implemented")
    
    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
