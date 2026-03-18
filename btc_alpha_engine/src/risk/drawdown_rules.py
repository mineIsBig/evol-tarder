"""Drawdown rules for BTC Alpha Engine."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Optional

from src.common.config import load_risk_limits_config
from src.common.logging import get_logger

logger = get_logger(__name__)


@dataclass
class DayState:
    """Daily trading state for risk management."""
    
    date: datetime  # Date at 00:00 UTC
    opening_equity: float
    eod_high_water_mark: float
    daily_loss_floor: float
    eod_trailing_floor: float
    can_trade: bool = True
    breach_reason: Optional[str] = None
    
    @classmethod
    def from_equity(cls, date: datetime, equity: float) -> "DayState":
        """Create DayState from current equity.
        
        Args:
            date: Date at 00:00 UTC
            equity: Opening equity
            
        Returns:
            DayState instance
        """
        config = load_risk_limits_config()
        daily_loss_limit = config["daily_loss_limit"]  # 5%
        eod_trailing_limit = config["eod_trailing_loss_limit"]  # 5%
        
        return cls(
            date=date,
            opening_equity=equity,
            eod_high_water_mark=equity,
            daily_loss_floor=equity * (1 - daily_loss_limit),
            eod_trailing_floor=equity * (1 - eod_trailing_limit),
        )
    
    def update_eod_high_water_mark(self, eod_equity: float) -> None:
        """Update end-of-day high water mark.
        
        Args:
            eod_equity: End-of-day equity
        """
        if eod_equity > self.eod_high_water_mark:
            self.eod_high_water_mark = eod_equity
            
            # Update trailing floor
            config = load_risk_limits_config()
            eod_trailing_limit = config["eod_trailing_loss_limit"]
            self.eod_trailing_floor = eod_equity * (1 - eod_trailing_limit)
            
            logger.info(
                "Updated EOD high water mark",
                new_hwm=eod_equity,
                new_floor=self.eod_trailing_floor,
            )


class DrawdownRules:
    """Enforce drawdown rules."""
    
    def __init__(self):
        self.config = load_risk_limits_config()
        self.daily_loss_limit = self.config["daily_loss_limit"]  # 5%
        self.eod_trailing_limit = self.config["eod_trailing_loss_limit"]  # 5%
    
    def check_daily_loss(
        self,
        current_equity: float,
        day_state: DayState,
    ) -> Dict:
        """Check daily loss limit.
        
        Rule 1: Account equity cannot drop more than 5% from day's opening equity.
        
        Args:
            current_equity: Current account equity
            day_state: Current day state
            
        Returns:
            Dictionary with check result
        """
        if current_equity < day_state.daily_loss_floor:
            return {
                "breached": True,
                "rule": "daily_loss_limit",
                "limit": day_state.daily_loss_floor,
                "current": current_equity,
                "loss_pct": (day_state.opening_equity - current_equity) / day_state.opening_equity,
            }
        
        return {
            "breached": False,
            "current": current_equity,
            "floor": day_state.daily_loss_floor,
        }
    
    def check_eod_trailing(
        self,
        current_equity: float,
        day_state: DayState,
    ) -> Dict:
        """Check EOD trailing loss limit.
        
        Rule 2: End-of-day equity cannot drop more than 5% from EOD high water mark.
        
        Args:
            current_equity: Current account equity
            day_state: Current day state
            
        Returns:
            Dictionary with check result
        """
        if current_equity < day_state.eod_trailing_floor:
            return {
                "breached": True,
                "rule": "eod_trailing_loss_limit",
                "limit": day_state.eod_trailing_floor,
                "current": current_equity,
                "loss_pct": (day_state.eod_high_water_mark - current_equity) / day_state.eod_high_water_mark,
            }
        
        return {
            "breached": False,
            "current": current_equity,
            "floor": day_state.eod_trailing_floor,
        }
    
    def check_all(
        self,
        current_equity: float,
        day_state: DayState,
    ) -> Dict:
        """Check all drawdown rules.
        
        Args:
            current_equity: Current account equity
            day_state: Current day state
            
        Returns:
            Dictionary with all check results
        """
        daily_check = self.check_daily_loss(current_equity, day_state)
        eod_check = self.check_eod_trailing(current_equity, day_state)
        
        breached = daily_check["breached"] or eod_check["breached"]
        
        result = {
            "breached": breached,
            "daily_loss": daily_check,
            "eod_trailing": eod_check,
        }
        
        if breached:
            reasons = []
            if daily_check["breached"]:
                reasons.append("daily_loss_limit")
            if eod_check["breached"]:
                reasons.append("eod_trailing_loss_limit")
            result["breach_reasons"] = reasons
            
            logger.error(
                "Drawdown rule breached",
                reasons=reasons,
                current_equity=current_equity,
            )
        
        return result