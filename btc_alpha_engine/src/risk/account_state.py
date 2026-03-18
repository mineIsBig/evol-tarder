"""Account state management for BTC Alpha Engine."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


@dataclass
class AccountState:
    """Current account state."""
    
    timestamp: datetime
    equity: float
    cash: float
    margin_used: float
    margin_available: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    can_trade: bool = True
    breach_reason: Optional[str] = None
    
    # Position info
    position_size: float = 0.0  # Positive for long, negative for short
    position_notional: float = 0.0
    entry_price: float = 0.0
    
    def update_from_fill(
        self,
        side: int,
        quantity: float,
        price: float,
        commission: float,
    ) -> None:
        """Update state from a fill.
        
        Args:
            side: Trade side (1 for buy, -1 for sell)
            quantity: Fill quantity
            price: Fill price
            commission: Commission paid
        """
        notional = quantity * price
        
        if side == 1:  # Buy
            self.cash -= notional + commission
            self.position_size += quantity
        else:  # Sell
            self.cash += notional - commission
            self.position_size -= quantity
        
        # Update realized PnL if closing position
        if self.position_size == 0:
            self.realized_pnl += self.unrealized_pnl
            self.unrealized_pnl = 0
            self.entry_price = 0
        
        self._recalculate()
        
        logger.info(
            "Updated account from fill",
            side=side,
            quantity=quantity,
            price=price,
            new_position=self.position_size,
        )
    
    def update_mark_price(self, mark_price: float) -> None:
        """Update unrealized PnL based on current mark price.
        
        Args:
            mark_price: Current mark price
        """
        if self.position_size != 0 and self.entry_price > 0:
            self.unrealized_pnl = self.position_size * (mark_price - self.entry_price)
        
        self._recalculate()
    
    def _recalculate(self) -> None:
        """Recalculate derived values."""
        self.position_notional = abs(self.position_size * self.entry_price) if self.entry_price > 0 else 0
        self.equity = self.cash + self.unrealized_pnl
        self.margin_available = self.equity - self.margin_used
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "equity": self.equity,
            "cash": self.cash,
            "margin_used": self.margin_used,
            "margin_available": self.margin_available,
            "unrealized_pnl": self.unrealized_pnl,
            "realized_pnl": self.realized_pnl,
            "can_trade": self.can_trade,
            "breach_reason": self.breach_reason,
            "position_size": self.position_size,
            "position_notional": self.position_notional,
        }