"""Constraint checking for BTC Alpha Engine."""
from typing import Dict, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


class ConstraintChecker:
    """Check portfolio and trading constraints."""
    
    def __init__(
        self,
        max_position_size: float = 0.1,  # 10% of equity
        max_leverage: float = 5.0,
        max_orders_per_hour: int = 10,
    ):
        self.max_position_size = max_position_size
        self.max_leverage = max_leverage
        self.max_orders_per_hour = max_orders_per_hour
    
    def check_position_size(
        self,
        position_size: float,
        equity: float,
    ) -> Dict:
        """Check if position size is within limits.
        
        Args:
            position_size: Proposed position size
            equity: Current equity
            
        Returns:
            Dictionary with check result
        """
        position_pct = abs(position_size) / equity if equity > 0 else 0
        
        if position_pct > self.max_position_size:
            return {
                "passed": False,
                "reason": "position_size_exceeded",
                "limit": self.max_position_size,
                "actual": position_pct,
            }
        
        return {
            "passed": True,
            "position_pct": position_pct,
        }
    
    def check_leverage(
        self,
        total_notional: float,
        equity: float,
    ) -> Dict:
        """Check if leverage is within limits.
        
        Args:
            total_notional: Total notional exposure
            equity: Current equity
            
        Returns:
            Dictionary with check result
        """
        if equity <= 0:
            return {
                "passed": False,
                "reason": "insufficient_equity",
            }
        
        leverage = total_notional / equity
        
        if leverage > self.max_leverage:
            return {
                "passed": False,
                "reason": "leverage_exceeded",
                "limit": self.max_leverage,
                "actual": leverage,
            }
        
        return {
            "passed": True,
            "leverage": leverage,
        }
    
    def check_order_rate(
        self,
        orders_last_hour: int,
    ) -> Dict:
        """Check if order rate is within limits.
        
        Args:
            orders_last_hour: Number of orders in last hour
            
        Returns:
            Dictionary with check result
        """
        if orders_last_hour >= self.max_orders_per_hour:
            return {
                "passed": False,
                "reason": "order_rate_exceeded",
                "limit": self.max_orders_per_hour,
                "actual": orders_last_hour,
            }
        
        return {
            "passed": True,
            "orders_last_hour": orders_last_hour,
        }
    
    def check_all_constraints(
        self,
        position_size: float,
        total_notional: float,
        equity: float,
        orders_last_hour: int,
    ) -> Dict:
        """Check all constraints.
        
        Args:
            position_size: Proposed position size
            total_notional: Total notional exposure
            equity: Current equity
            orders_last_hour: Orders in last hour
            
        Returns:
            Dictionary with all check results
        """
        results = {
            "position_size": self.check_position_size(position_size, equity),
            "leverage": self.check_leverage(total_notional, equity),
            "order_rate": self.check_order_rate(orders_last_hour),
        }
        
        # Overall result
        all_passed = all(r["passed"] for r in results.values())
        
        results["all_passed"] = all_passed
        
        if not all_passed:
            failed = [k for k, v in results.items() if not v.get("passed", True)]
            results["failed_constraints"] = failed
            logger.warning("Constraints violated", failed=failed)
        
        return results