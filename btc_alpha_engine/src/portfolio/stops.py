"""Stop management for BTC Alpha Engine."""
from typing import Dict, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


class StopManager:
    """Manage stop losses and take profits."""
    
    def __init__(
        self,
        stop_loss_pct: float = 0.02,  # 2%
        take_profit_pct: float = 0.04,  # 4%
        trailing_stop_pct: float = 0.015,  # 1.5%
    ):
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.trailing_stop_pct = trailing_stop_pct
    
    def calculate_stop_levels(
        self,
        entry_price: float,
        side: int,
    ) -> Dict:
        """Calculate stop loss and take profit levels.
        
        Args:
            entry_price: Entry price
            side: Position side (1 for long, -1 for short)
            
        Returns:
            Dictionary with stop levels
        """
        if side == 1:  # Long
            stop_loss = entry_price * (1 - self.stop_loss_pct)
            take_profit = entry_price * (1 + self.take_profit_pct)
        elif side == -1:  # Short
            stop_loss = entry_price * (1 + self.stop_loss_pct)
            take_profit = entry_price * (1 - self.take_profit_pct)
        else:
            return {}
        
        return {
            "stop_loss": stop_loss,
            "take_profit": take_profit,
            "entry_price": entry_price,
            "side": side,
        }
    
    def update_trailing_stop(
        self,
        current_price: float,
        highest_price: float,
        lowest_price: float,
        side: int,
        current_stop: Optional[float] = None,
    ) -> float:
        """Update trailing stop price.
        
        Args:
            current_price: Current market price
            highest_price: Highest price since entry
            lowest_price: Lowest price since entry
            side: Position side
            current_stop: Current stop price
            
        Returns:
            Updated stop price
        """
        if side == 1:  # Long
            # Trail below highest price
            new_stop = highest_price * (1 - self.trailing_stop_pct)
            if current_stop is not None:
                return max(new_stop, current_stop)
            return new_stop
        elif side == -1:  # Short
            # Trail above lowest price
            new_stop = lowest_price * (1 + self.trailing_stop_pct)
            if current_stop is not None:
                return min(new_stop, current_stop)
            return new_stop
        
        return current_stop or 0
    
    def check_stop_triggered(
        self,
        current_price: float,
        stop_levels: Dict,
    ) -> Optional[str]:
        """Check if any stop has been triggered.
        
        Args:
            current_price: Current market price
            stop_levels: Dictionary with stop levels
            
        Returns:
            Stop type if triggered, None otherwise
        """
        side = stop_levels.get("side")
        
        if side == 1:  # Long
            if current_price <= stop_levels.get("stop_loss", 0):
                return "stop_loss"
            if current_price >= stop_levels.get("take_profit", float("inf")):
                return "take_profit"
        elif side == -1:  # Short
            if current_price >= stop_levels.get("stop_loss", float("inf")):
                return "stop_loss"
            if current_price <= stop_levels.get("take_profit", 0):
                return "take_profit"
        
        return None