"""Slippage model for BTC Alpha Engine."""
import random
from typing import Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


class SlippageModel:
    """Model price slippage for paper trading."""
    
    def __init__(
        self,
        base_slippage_bps: float = 5.0,  # 5 basis points
        volatility_factor: float = 1.0,
        size_factor: float = 0.1,
    ):
        self.base_slippage_bps = base_slippage_bps
        self.volatility_factor = volatility_factor
        self.size_factor = size_factor
    
    def apply_slippage(
        self,
        price: float,
        side: int,
        quantity: float,
        volatility: Optional[float] = None,
    ) -> float:
        """Apply slippage to price.
        
        Args:
            price: Base price
            side: Trade side (1 for buy, -1 for sell)
            quantity: Trade quantity
            volatility: Current volatility (optional)
            
        Returns:
            Price with slippage applied
        """
        # Base slippage in bps
        slippage_bps = self.base_slippage_bps
        
        # Add volatility component
        if volatility:
            slippage_bps += volatility * 10000 * self.volatility_factor
        
        # Add size component (larger orders = more slippage)
        slippage_bps += quantity * self.size_factor
        
        # Convert to percentage
        slippage_pct = slippage_bps / 10000
        
        # Add random component (0-50% of base slippage)
        random_factor = random.uniform(0, 0.5)
        slippage_pct *= (1 + random_factor)
        
        # Apply slippage (adverse for both sides)
        if side == 1:  # Buy - pay more
            slipped_price = price * (1 + slippage_pct)
        else:  # Sell - receive less
            slipped_price = price * (1 - slippage_pct)
        
        return slipped_price
    
    def estimate_slippage(
        self,
        price: float,
        quantity: float,
        volatility: Optional[float] = None,
    ) -> float:
        """Estimate slippage amount without applying.
        
        Args:
            price: Base price
            quantity: Trade quantity
            volatility: Current volatility
            
        Returns:
            Estimated slippage in price terms
        """
        slippage_bps = self.base_slippage_bps
        
        if volatility:
            slippage_bps += volatility * 10000 * self.volatility_factor
        
        slippage_bps += quantity * self.size_factor
        
        slippage_pct = slippage_bps / 10000
        
        return price * slippage_pct