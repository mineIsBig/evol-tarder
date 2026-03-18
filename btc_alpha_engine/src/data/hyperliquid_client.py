"""Hyperliquid API client for market data and trading."""
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import httpx
from pydantic import BaseModel

from src.common.config import load_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData, Side, OrderType, OrderStatus, Order, Fill

logger = get_logger(__name__)


class HyperliquidCandle(BaseModel):
    """Hyperliquid candle data."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class HyperliquidClient:
    """Hyperliquid API client with paper trading support."""
    
    def __init__(self):
        self.settings = load_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.base_url = (
            self.config["testnet_url"] 
            if self.settings.paper_mode 
            else self.config["mainnet_url"]
        )
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        
        # Live trading is disabled by default
        self.live_trading_enabled = self.settings.live_trading_enabled and not self.settings.paper_mode
        
        if self.live_trading_enabled:
            logger.warning("LIVE TRADING IS ENABLED - Use with caution!")
            if not self.settings.hyperliquid_private_key or not self.settings.hyperliquid_public_key:
                raise ValueError("Live trading enabled but API keys not configured")
        
        self.last_request_time = 0
    
    def _wait_for_rate_limit(self):
        """Wait if necessary to respect rate limits."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 0.1  # 10 requests per second max
        
        if time_since_last < min_interval:
            sleep_time = min_interval - time_since_last
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None, 
                      method: str = "GET") -> Dict[str, Any]:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                self._wait_for_rate_limit()
                
                if method == "GET":
                    response = httpx.get(url, params=params, timeout=self.timeout)
                else:
                    response = httpx.post(url, json=params, timeout=self.timeout)
                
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
    
    def get_candles(self, coin: str = "BTC", interval: str = "1h",
                   start_time: Optional[int] = None,
                   end_time: Optional[int] = None) -> List[HyperliquidCandle]:
        """Get historical candle data."""
        params = {
            "coin": coin,
            "interval": interval
        }
        
        if start_time:
            params["startTime"] = start_time
        if end_time:
            params["endTime"] = end_time
        
        data = self._make_request("info/candles", params)
        
        candles = []
        for item in data:
            candles.append(HyperliquidCandle(
                timestamp=datetime.fromtimestamp(item["t"] / 1000),
                open=float(item["o"]),
                high=float(item["h"]),
                low=float(item["l"]),
                close=float(item["c"]),
                volume=float(item["v"])
            ))
        
        return candles
    
    def get_order_book(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get current order book."""
        params = {"coin": coin}
        return self._make_request("info/orderbook", params)
    
    def get_ticker(self, coin: str = "BTC") -> Dict[str, Any]:
        """Get current ticker data."""
        params = {"coin": coin}
        return self._make_request("info/ticker", params)
    
    def get_account_info(self) -> Dict[str, Any]:
        """Get account information."""
        if not self.live_trading_enabled:
            logger.debug("Paper mode - returning mock account info")
            return self._get_mock_account_info()
        
        # TODO: Implement actual account info retrieval for live trading
        raise NotImplementedError("Live trading account info not yet implemented")
    
    def _get_mock_account_info(self) -> Dict[str, Any]:
        """Get mock account info for paper trading."""
        return {
            "equity": 100000.0,
            "cash": 100000.0,
            "margin_used": 0.0,
            "margin_available": 100000.0,
            "positions": []
        }
    
    def place_order(self, coin: str, side: Side, quantity: float,
                   order_type: OrderType = OrderType.MARKET,
                   price: Optional[float] = None) -> Order:
        """Place an order."""
        if not self.live_trading_enabled:
            logger.info(f"Paper trade: {side.value} {quantity} {coin} @ {order_type.value}")
            return self._create_paper_order(coin, side, quantity, order_type, price)
        
        # TODO: Implement actual order placement for live trading
        raise NotImplementedError("Live trading order placement not yet implemented")
    
    def _create_paper_order(self, coin: str, side: Side, quantity: float,
                           order_type: OrderType, price: Optional[float]) -> Order:
        """Create a paper trading order."""
        from datetime import datetime
        import uuid
        
        order_id = f"paper_{uuid.uuid4().hex[:8]}"
        
        # Get current price for paper trading
        ticker = self.get_ticker(coin)
        current_price = float(ticker.get("markPrice", 0))
        
        if order_type == OrderType.MARKET:
            fill_price = current_price
        else:
            fill_price = price or current_price
        
        return Order(
            order_id=order_id,
            timestamp=datetime.utcnow(),
            symbol=coin,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            status=OrderStatus.FILLED,
            filled_quantity=quantity,
            avg_fill_price=fill_price,
            metadata={"paper_trade": True}
        )
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order."""
        if not self.live_trading_enabled:
            logger.info(f"Paper trade: cancel order {order_id}")
            return True
        
        # TODO: Implement actual order cancellation for live trading
        raise NotImplementedError("Live trading order cancellation not yet implemented")
    
    def cancel_all_orders(self, coin: Optional[str] = None) -> bool:
        """Cancel all orders."""
        if not self.live_trading_enabled:
            logger.info(f"Paper trade: cancel all orders for {coin or 'all'}")
            return True
        
        # TODO: Implement actual order cancellation for live trading
        raise NotImplementedError("Live trading cancel all not yet implemented")
    
    def get_positions(self, coin: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get current positions."""
        if not self.live_trading_enabled:
            return []
        
        # TODO: Implement actual position retrieval for live trading
        raise NotImplementedError("Live trading position retrieval not yet implemented")
    
    def flatten_position(self, coin: str) -> bool:
        """Flatten position for a coin."""
        if not self.live_trading_enabled:
            logger.info(f"Paper trade: flatten position for {coin}")
            return True
        
        # TODO: Implement actual position flattening for live trading
        raise NotImplementedError("Live trading position flattening not yet implemented")
