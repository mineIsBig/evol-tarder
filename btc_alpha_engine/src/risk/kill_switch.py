"""Kill switch for BTC Alpha Engine."""
from datetime import datetime
from typing import Dict, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


class KillSwitch:
    """Emergency kill switch for trading."""
    
    def __init__(self):
        self.activated = False
        self.activation_time: Optional[datetime] = None
        self.reason: Optional[str] = None
        self.operator_override = False
    
    def activate(self, reason: str) -> None:
        """Activate kill switch.
        
        Args:
            reason: Reason for activation
        """
        if self.activated:
            logger.warning("Kill switch already activated", reason=self.reason)
            return
        
        self.activated = True
        self.activation_time = datetime.utcnow()
        self.reason = reason
        
        logger.critical(
            "KILL SWITCH ACTIVATED",
            reason=reason,
            timestamp=self.activation_time.isoformat(),
        )
    
    def deactivate(self, operator_id: str) -> None:
        """Deactivate kill switch (requires operator).
        
        Args:
            operator_id: Operator ID for audit
        """
        if not self.activated:
            logger.warning("Kill switch not active")
            return
        
        self.activated = False
        self.operator_override = True
        
        logger.critical(
            "KILL SWITCH DEACTIVATED",
            operator_id=operator_id,
            previous_reason=self.reason,
            activation_time=self.activation_time.isoformat() if self.activation_time else None,
        )
        
        self.reason = None
        self.activation_time = None
    
    def check(self) -> Dict:
        """Check kill switch status.
        
        Returns:
            Dictionary with status
        """
        return {
            "active": self.activated,
            "reason": self.reason,
            "activation_time": self.activation_time.isoformat() if self.activation_time else None,
            "operator_override": self.operator_override,
        }
    
    def can_trade(self) -> bool:
        """Check if trading is allowed.
        
        Returns:
            True if trading is allowed
        """
        return not self.activated