"""Order router for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

from src.common.config import load_live_trading_config
from src.common.logging import get_logger
from src.execution.paper_broker import PaperBroker

logger = get_logger(__name__)


@dataclass
class Order:
    """Order data structure."""
    order_id: str
    timestamp: datetime
    symbol: str
    side: int  # 1 for buy, -1 for sell
    order_type: str  # market, limit
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None


@dataclass
class Fill:
    """Fill data structure."""
    fill_id: str
    order_id: str
    timestamp: datetime
    symbol: str
    side: int
    quantity: float
    price: float
    commission: float


class OrderRouter:
    """Route orders to appropriate broker."""
    
    def __init__(self):
        self.config = load_live_trading_config()
        self.live_trading_enabled = self.config.get("live_trading_enabled", False)
        self.paper_mode = self.config.get("paper_mode", True)
        
        # Initialize paper broker
        self.paper_broker = PaperBroker()
        
        # Live broker (only if enabled)
        self.live_broker = None
        if self.live_trading_enabled and not self.paper_mode:
            from src.execution.hyperliquid_adapter import HyperliquidAdapter
            self.live_broker = HyperliquidAdapter()
            logger.info("Live trading enabled - using Hyperliquid adapter")
        else:
            logger.info("Paper trading mode - using paper broker")
    
    def submit_order(self, order: Order) -> Dict:
        """Submit order to appropriate broker.
        
        Args:
            order: Order to submit
            
        Returns:
            Dictionary with submission result
        """
        if self.live_broker and self.live_trading_enabled and not self.paper_mode:
            return self._submit_live(order)
        else:
            return self._submit_paper(order)
    
    def _submit_paper(self, order: Order) -> Dict:
        """Submit order to paper broker.
        
        Args:
            order: Order to submit
            
        Returns:
            Submission result
        """
        try:
            result = self.paper_broker.submit_order(order)
            logger.info(
                "Paper order submitted",
                order_id=order.order_id,
                side=order.side,
                quantity=order.quantity,
            )
            return result
        except Exception as e:
            logger.error("Paper order submission failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "order_id": order.order_id,
            }
    
    def _submit_live(self, order: Order) -> Dict:
        """Submit order to live broker.
        
        Args:
            order: Order to submit
            
        Returns:
            Submission result
        """
        # This should only be called if live trading is enabled
        if not self.live_broker:
            return {
                "success": False,
                "error": "Live broker not initialized",
                "order_id": order.order_id,
            }
        
        try:
            result = self.live_broker.submit_order(order)
            logger.info(
                "Live order submitted",
                order_id=order.order_id,
                side=order.side,
                quantity=order.quantity,
            )
            return result
        except Exception as e:
            logger.error("Live order submission failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "order_id": order.order_id,
            }
    
    def cancel_order(self, order_id: str) -> Dict:
        """Cancel an order.
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            Cancellation result
        """
        # Try paper broker first
        result = self.paper_broker.cancel_order(order_id)
        
        if not result.get("success") and self.live_broker:
            result = self.live_broker.cancel_order(order_id)
        
        return result
    
    def cancel_all_orders(self) -> Dict:
        """Cancel all open orders.
        
        Returns:
            Cancellation result
        """
        results = {
            "paper": self.paper_broker.cancel_all_orders(),
        }
        
        if self.live_broker:
            results["live"] = self.live_broker.cancel_all_orders()
        
        logger.info("Cancelled all orders", results=results)
        
        return results
    
    def get_position(self, symbol: str) -> Optional[Dict]:
        """Get current position for symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Position dictionary or None
        """
        # Always check paper broker
        position = self.paper_broker.get_position(symbol)
        
        # If live trading, also check live broker
        if self.live_broker and not self.paper_mode:
            live_position = self.live_broker.get_position(symbol)
            if live_position:
                return live_position
        
        return position
    
    def flatten_position(self, symbol: str) -> Dict:
        """Flatten position for symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Flatten result
        """
        position = self.get_position(symbol)
        
        if not position or position.get("quantity", 0) == 0:
            return {
                "success": True,
                "message": "No position to flatten",
            }
        
        # Create flatten order
        current_qty = position["quantity"]
        flatten_side = -1 if current_qty > 0 else 1
        
        order = Order(
            order_id=f"flatten_{symbol}_{datetime.utcnow().timestamp()}",
            timestamp=datetime.utcnow(),
            symbol=symbol,
            side=flatten_side,
            order_type="market",
            quantity=abs(current_qty),
        )
        
        result = self.submit_order(order)
        
        logger.info(
            "Flattened position",
            symbol=symbol,
            previous_qty=current_qty,
            result=result.get("success"),
        )
        
        return result