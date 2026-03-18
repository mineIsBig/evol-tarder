"""Exposure management for BTC Alpha Engine."""
from typing import Dict, List

from src.common.logging import get_logger

logger = get_logger(__name__)


class ExposureManager:
    """Manage portfolio exposure."""
    
    def __init__(self, max_leverage: float = 5.0):
        self.max_leverage = max_leverage
    
    def calculate_exposure(
        self,
        positions: List[Dict],
    ) -> Dict:
        """Calculate total exposure from positions.
        
        Args:
            positions: List of position dictionaries
            
        Returns:
            Dictionary with exposure metrics
        """
        long_exposure = 0.0
        short_exposure = 0.0
        
        for pos in positions:
            notional = pos.get("notional", 0)
            if pos.get("side") == "long":
                long_exposure += notional
            elif pos.get("side") == "short":
                short_exposure += notional
        
        gross_exposure = long_exposure + short_exposure
        net_exposure = long_exposure - short_exposure
        
        return {
            "long_exposure": long_exposure,
            "short_exposure": short_exposure,
            "gross_exposure": gross_exposure,
            "net_exposure": net_exposure,
        }
    
    def check_leverage(
        self,
        gross_exposure: float,
        equity: float,
    ) -> Dict:
        """Check if leverage is within limits.
        
        Args:
            gross_exposure: Total gross exposure
            equity: Account equity
            
        Returns:
            Dictionary with check result
        """
        if equity <= 0:
            return {
                "within_limit": False,
                "leverage": float("inf"),
                "max_leverage": self.max_leverage,
            }
        
        leverage = gross_exposure / equity
        
        return {
            "within_limit": leverage <= self.max_leverage,
            "leverage": leverage,
            "max_leverage": self.max_leverage,
        }