"""Position sizing for BTC Alpha Engine."""
from typing import Dict, Optional

import numpy as np
import pandas as pd

from src.common.config import load_risk_limits_config
from src.common.logging import get_logger

logger = get_logger(__name__)


class PositionSizer:
    """Calculate position sizes with risk controls."""
    
    def __init__(self):
        self.config = load_risk_limits_config()
        self.max_position_size = self.config["max_position_size"]  # 10% of equity
        self.max_leverage = self.config["max_leverage"]
        self.min_equity_headroom = self.config["min_equity_headroom"]
        self.volatility_lookback = self.config["volatility_lookback"]
    
    def calculate_volatility_adjusted_size(
        self,
        equity: float,
        volatility: float,
        target_volatility: float = 0.15,  # 15% annualized
    ) -> float:
        """Calculate position size based on volatility.
        
        Args:
            equity: Current equity
            volatility: Current volatility (annualized)
            target_volatility: Target volatility
            
        Returns:
            Position size in base currency
        """
        if volatility <= 0:
            return 0
        
        # Volatility scaling: lower vol = larger size
        vol_scalar = target_volatility / volatility
        
        # Base position size
        base_size = equity * self.max_position_size
        
        # Adjust for volatility
        adjusted_size = base_size * vol_scalar
        
        # Cap at max position size
        max_size = equity * self.max_position_size
        
        return min(adjusted_size, max_size)
    
    def calculate_drawdown_adjusted_size(
        self,
        equity: float,
        high_water_mark: float,
        base_size: float,
    ) -> float:
        """Reduce position size based on drawdown.
        
        Args:
            equity: Current equity
            high_water_mark: High water mark
            base_size: Base position size
            
        Returns:
            Adjusted position size
        """
        if high_water_mark <= 0:
            return base_size
        
        drawdown = (high_water_mark - equity) / high_water_mark
        
        if drawdown <= 0:
            return base_size
        
        # Reduce size as drawdown increases
        # At 5% drawdown, reduce to 50%
        # At 10% drawdown, reduce to 0%
        reduction_factor = max(0, 1 - drawdown / 0.05)
        
        adjusted_size = base_size * reduction_factor
        
        logger.info(
            "Drawdown adjustment",
            drawdown=drawdown,
            reduction_factor=reduction_factor,
            base_size=base_size,
            adjusted_size=adjusted_size,
        )
        
        return adjusted_size
    
    def calculate_confidence_adjusted_size(
        self,
        base_size: float,
        confidence: float,
    ) -> float:
        """Adjust position size based on model confidence.
        
        Args:
            base_size: Base position size
            confidence: Model confidence (0-1)
            
        Returns:
            Adjusted position size
        """
        # Scale by confidence
        return base_size * confidence
    
    def calculate_position_size(
        self,
        signal_side: int,
        equity: float,
        volatility: float,
        confidence: float,
        high_water_mark: float,
        current_position: float = 0,
    ) -> Dict:
        """Calculate final position size with all adjustments.
        
        Args:
            signal_side: Signal side (-1, 0, 1)
            equity: Current equity
            volatility: Current volatility
            confidence: Model confidence
            high_water_mark: High water mark
            current_position: Current position size
            
        Returns:
            Dictionary with sizing information
        """
        if signal_side == 0:
            return {
                "target_position": 0,
                "target_notional": 0,
                "size": 0,
                "reason": "neutral_signal",
            }
        
        # Check equity headroom
        if equity < high_water_mark * self.min_equity_headroom:
            logger.warning("Insufficient equity headroom", equity=equity, hwm=high_water_mark)
            return {
                "target_position": current_position,
                "target_notional": 0,
                "size": 0,
                "reason": "insufficient_headroom",
            }
        
        # Base volatility-adjusted size
        base_size = self.calculate_volatility_adjusted_size(equity, volatility)
        
        # Drawdown adjustment
        dd_adjusted = self.calculate_drawdown_adjusted_size(equity, high_water_mark, base_size)
        
        # Confidence adjustment
        final_size = self.calculate_confidence_adjusted_size(dd_adjusted, confidence)
        
        # Apply leverage limit
        max_notional = equity * self.max_leverage
        final_size = min(final_size, max_notional)
        
        # Calculate target position
        target_notional = final_size * signal_side
        
        logger.info(
            "Calculated position size",
            side=signal_side,
            base_size=base_size,
            final_size=final_size,
            target_notional=target_notional,
        )
        
        return {
            "target_position": signal_side,
            "target_notional": target_notional,
            "size": final_size,
            "base_size": base_size,
            "dd_adjusted": dd_adjusted,
            "reason": "success",
        }