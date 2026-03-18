"""Paper broker for BTC Alpha Engine."""
from datetime import datetime
from typing import Dict, List, Optional

from src.common.logging import get_logger
from src.execution.order_router import Fill, Order
from src.execution.slippage_model import SlippageModel

logger = get_logger(__name__)


class PaperBroker:
    """Paper trading broker for backtesting and simulation."""
    
    def __init__(self):
        self.orders: Dict[str, Order] = {}
        self.fills: List[Fill] = []
        self.positions: Dict[str, Dict] = {}
        self.slippage_model = SlippageModel()
        self.cash = 100000.0  # Starting cash
        self.equity = self.cash
    
    def submit_order(self, order: Order) -> Dict:
        """Submit order for paper trading.
        
        Args:
            order: Order to submit
            
        Returns:
            Submission result
        """
        # Store order
        self.orders[order.order_id] = order
        
        # For market orders, fill immediately
        if order.order_type == "market":
            return self._fill_order(order)
        
        # For limit orders, store as open
        return {
            "success": True,
            "order_id": order.order_id,
            "status": "open",
            "message": "Limit order placed (paper)",
        }
    
    def _fill_order(self, order: Order) -> Dict:
        """Fill an order with simulated execution.
        
        Args:
            order: Order to fill
            
        Returns:
            Fill result
        """
        # Get current price (in real implementation, would fetch from market data)
        # For paper trading, we use the order price or a simulated price
        fill_price = order.price or self._get_simulated_price(order.symbol)
        
        # Apply slippage
        fill_price = self.slippage_model.apply_slippage(
            fill_price, order.side, order.quantity
        )
        
        # Calculate commission (0.1% taker fee)
        notional = order.quantity * fill_price
        commission = notional * 0.001
        
        # Create fill
        fill = Fill(
            fill_id=f"fill_{order.order_id}_{datetime.utcnow().timestamp()}",
            order_id=order.order_id,
            timestamp=datetime.utcnow(),
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=fill_price,
            commission=commission,
        )
        
        self.fills.append(fill)
        
        # Update position
        self._update_position(order.symbol, order.side, order.quantity, fill_price, commission)
        
        logger.info(
            "Paper order filled",
            order_id=order.order_id,
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=fill_price,
            commission=commission,
        )
        
        return {
            "success": True,
            "order_id": order.order_id,
            "fill_id": fill.fill_id,
            "status": "filled",
            "fill_price": fill_price,
            "commission": commission,
        }
    
    def _get_simulated_price(self, symbol: str) -> float:
        """Get simulated price for symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Simulated price
        """
        # In real implementation, would fetch from market data
        # For now, return a placeholder
        return 50000.0  # BTC placeholder
    
    def _update_position(
        self,
        symbol: str,
        side: int,
        quantity: float,
        price: float,
        commission: float,
    ) -> None:
        """Update position after fill.
        
        Args:
            symbol: Trading symbol
            side: Trade side
            quantity: Fill quantity
            price: Fill price
            commission: Commission paid
        """
        if symbol not in self.positions:
            self.positions[symbol] = {
                "quantity": 0.0,
                "avg_entry_price": 0.0,
                "unrealized_pnl": 0.0,
                "realized_pnl": 0.0,
            }
        
        pos = self.positions[symbol]
        
        # Calculate new position
        if side == 1:  # Buy
            new_qty = pos["quantity"] + quantity
        else:  # Sell
            new_qty = pos["quantity"] - quantity
        
        # Calculate realized PnL if reducing position
        if (pos["quantity"] > 0 and side == -1) or (pos["quantity"] < 0 and side == 1):
            qty_closed = min(abs(pos["quantity"]), quantity)
            pnl = qty_closed * (price - pos["avg_entry_price"])
            if pos["quantity"] < 0:
                pnl = -pnl
            pos["realized_pnl"] += pnl - commission
        
        # Update average entry price
        if new_qty != 0:
            if pos["quantity"] == 0 or (pos["quantity"] > 0 and side == 1) or (pos["quantity"] < 0 and side == -1):
                # Adding to position
                total_cost = pos["quantity"] * pos["avg_entry_price"] + quantity * price
                pos["avg_entry_price"] = abs(total_cost / new_qty) if new_qty != 0 else 0
            # else: reducing position, avg price stays same
        else:
            pos["avg_entry_price"] = 0
        
        pos["quantity"] = new_qty
        
        # Update cash
        notional = quantity * price
        if side == 1:
            self.cash -= notional + commission
        else:
            self.cash += notional - commission
        
        self._update_equity()
    
    def _update_equity(self) -> None:
        """Update total equity."""
        position_value = sum(
            pos["quantity"] * pos["avg_entry_price"]
            for pos in self.positions.values()
        )
        self.equity = self.cash + position_value
    
    def cancel_order(self, order_id: str) -> Dict:
        """Cancel an order.
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            Cancellation result
        """
        if order_id in self.orders:
            del self.orders[order_id]
            return {
                "success": True,
                "order_id": order_id,
                "status": "cancelled",
            }
        
        return {
            "success": False,
            "order_id": order_id,
            "error": "Order not found",
        }
    
    def cancel_all_orders(self) -> Dict:
        """Cancel all open orders.
        
        Returns:
            Cancellation result
        """
        count = len(self.orders)
        self.orders.clear()
        
        return {
            "success": True,
            "cancelled_count": count,
        }
    
    def get_position(self, symbol: str) -> Optional[Dict]:
        """Get current position for symbol.
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Position dictionary or None
        """
        return self.positions.get(symbol)
    
    def get_account_summary(self) -> Dict:
        """Get account summary.
        
        Returns:
            Account summary dictionary
        """
        return {
            "cash": self.cash,
            "equity": self.equity,
            "positions": self.positions,
            "open_orders": len(self.orders),
            "total_fills": len(self.fills),
        }