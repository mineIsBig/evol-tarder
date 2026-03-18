"""Hyperliquid API client for market data and trading."""
import json
import time
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Any, Tuple
import httpx

from src.common.config import get_settings, load_data_sources_config
from src.common.logging import get_logger
from src.common.types import MarketData, Side, Order, Fill, Position, OrderStatus


logger = get_logger(__name__)


class HyperliquidClient:
    """Client for Hyperliquid API with paper trading fallback."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = load_data_sources_config()["hyperliquid"]
        self.timeout = self.config["timeout"]
        self.retry_attempts = self.config["retry_attempts"]
        self.retry_backoff = self.config["retry_backoff"]
        
        # Use testnet by default unless live trading is enabled
        self.use_live = self.settings.live_trading_enabled
        self.base_url = (
            self.config["mainnet_url"] if self.use_live 
            else self.config["testnet_url"]
        )
        
        # Only use private key in live mode
        self.private_key = (
            self.settings.hyperliquid_private_key if self.use_live else ""
        )
        self.public_key = (
            self.settings.hyperliquid_public_key if self.use_live else ""
        )
        
        self.headers = {
            "Content-Type": "application/json",
        }
        
        logger.info(f"Hyperliquid client initialized - Live mode: {self.use_live}")
    
    def _make_request(self, method: str, endpoint: str, payload: Dict = None) -> Dict:
        """Make HTTP request with retry logic."""
        url = f"{self.base_url}/{endpoint}"
        
        for attempt in range(self.retry_attempts):
            try:
                if method == "GET":
                    response = httpx.get(url, headers=self.headers, timeout=self.timeout)
                else:
                    response = httpx.post(
                        url, 
                        headers=self.headers, 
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
            
            except Exception as e:
                logger.error(f"Request error: {str(e)}")
                if attempt == self.retry_attempts - 1:
                    raise
                time.sleep(self.retry_backoff * (2 ** attempt))
    
    def get_all_mids(self) -> Dict[str, float]:
        """Get all mid prices."""
        result = self._make_request("POST", "info", {"type": "allMids"})
        return result
    
    def get_candle_snapshot(
        self, 
        coin: str = "BTC", 
        interval: str = "1h",
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[MarketData]:
        """Get candle data."""
        payload = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": start_time or int((datetime.utcnow().timestamp() - 86400) * 1000),
                "endTime": end_time or int(datetime.utcnow().timestamp() * 1000),
            }
        }
        
        result = self._make_request("POST", "info", payload)
        
        candles = []
        for item in result:
            try:
                candle = MarketData(
                    timestamp=datetime.fromtimestamp(item["t"] / 1000),
                    symbol=coin,
                    open=float(item["o"]),
                    high=float(item["h"]),
                    low=float(item["l"]),
                    close=float(item["c"]),
                    volume=float(item["v"]),
                )
                candles.append(candle)
            except (KeyError, ValueError) as e:
                logger.warning(f"Skipping invalid candle data: {item}, error: {e}")
        
        return candles
    
    def get_l2_book(self, coin: str = "BTC") -> Dict:
        """Get L2 order book."""
        payload = {"type": "l2Book", "coin": coin}
        return self._make_request("POST", "info", payload)
    
    def get_user_state(self, user: str = None) -> Dict:
        """Get user state (clearinghouse state)."""
        if not user and not self.public_key:
            raise ValueError("No user address provided")
        
        payload = {"type": "clearinghouseState", "user": user or self.public_key}
        return self._make_request("POST", "info", payload)
    
    def get_open_orders(self, user: str = None) -> List[Dict]:
        """Get open orders for a user."""
        if not user and not self.public_key:
            raise ValueError("No user address provided")
        
        payload = {"type": "openOrders", "user": user or self.public_key}
        return self._make_request("POST", "info", payload)
    
    def place_order(
        self,
        coin: str,
        is_buy: bool,
        sz: Decimal,
        limit_px: Optional[Decimal] = None,
        order_type: str = "Limit",
        reduce_only: bool = False,
        cloid: Optional[str] = None
    ) -> Dict:
        """Place an order.
        
        TODO: This is a stub implementation. Live trading is disabled by default.
        For live implementation, you need to:
        1. Sign the order with your private key
        2. Submit to the exchange endpoint
        3. Handle order status tracking
        
        Currently returns a mock response for paper trading.
        """
        if not self.use_live:
            logger.info(f"PAPER TRADE: {order_type} order - {'BUY' if is_buy else 'SELL'} {sz} {coin} @ {limit_px}")
            return {
                "status": "paper_trade_accepted",
                "order_id": f"paper_{int(time.time() * 1000)}",
                "coin": coin,
                "side": "B" if is_buy else "A",
                "size": str(sz),
                "price": str(limit_px) if limit_px else "market"
            }
        
        # TODO: Implement actual live order submission
        # This requires signing the order with the private key
        # and submitting to the exchange
        raise NotImplementedError(
            "Live order submission not implemented. "
            "Set LIVE_TRADING_ENABLED=true and implement signing logic."
        )
    
    def cancel_order(self, coin: str, oid: int) -> Dict:
        """Cancel an order.
        
        TODO: Implement live order cancellation with proper signing.
        """
        if not self.use_live:
            logger.info(f"PAPER TRADE: Cancel order {oid} for {coin}")
            return {"status": "paper_cancel_accepted", "order_id": oid}
        
        raise NotImplementedError("Live order cancellation not implemented")
    
    def cancel_all_orders(self, coin: Optional[str] = None) -> Dict:
        """Cancel all orders.
        
        TODO: Implement live order cancellation with proper signing.
        """
        if not self.use_live:
            logger.info(f"PAPER TRADE: Cancel all orders for {coin or 'all coins'}")
            return {"status": "paper_cancel_all_accepted", "coin": coin}
        
        raise NotImplementedError("Live order cancellation not implemented")
    
    def get_positions(self, user: str = None) -> List[Position]:
        """Get current positions."""
        try:
            state = self.get_user_state(user)
            positions = []
            
            for pos in state.get("assetPositions", []):
                try:
                    position = Position(
                        timestamp=datetime.utcnow(),
                        symbol=pos["position"]["coin"],
                        side=pos["position"]["side"].lower(),
                        quantity=Decimal(str(pos["position"]["szi"])),
                        entry_price=Decimal(str(pos["position"]["entryPx"])) if pos["position"].get("entryPx") else None,
                        unrealized_pnl=Decimal(str(pos["position"]["unrealizedPnl"])),
                        margin_used=Decimal(str(pos["position"]["marginUsed"])),
                        leverage=float(pos["position"]["leverage"]["value"])
                    )
                    positions.append(position)
                except (KeyError, ValueError) as e:
                    logger.warning(f"Skipping invalid position: {pos}, error: {e}")
            
            return positions
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return []
    
    async def close(self) -> None:
        """Close the HTTP client."""
        pass  # For sync client, nothing to close