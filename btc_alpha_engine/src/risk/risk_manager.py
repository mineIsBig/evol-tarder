"""Risk manager for BTC Alpha Engine."""
from datetime import datetime, timedelta
from typing import Dict, Optional

from src.common.config import load_risk_limits_config
from src.common.logging import get_logger
from src.risk.account_state import AccountState
from src.risk.drawdown_rules import DayState, DrawdownRules
from src.risk.kill_switch import KillSwitch
from src.risk.exposure import ExposureManager

logger = get_logger(__name__)


class RiskManager:
    """Central risk management coordinator."""
    
    def __init__(self):
        self.config = load_risk_limits_config()
        self.drawdown_rules = DrawdownRules()
        self.kill_switch = KillSwitch()
        self.exposure_manager = ExposureManager(max_leverage=self.config["max_leverage"])
        
        self.day_state: Optional[DayState] = None
        self.last_check_time: Optional[datetime] = None
    
    def initialize_day(self, date: datetime, opening_equity: float) -> None:
        """Initialize trading day state.
        
        Args:
            date: Date at 00:00 UTC
            opening_equity: Opening equity
        """
        self.day_state = DayState.from_equity(date, opening_equity)
        
        logger.info(
            "Initialized trading day",
            date=date.isoformat(),
            opening_equity=opening_equity,
            daily_loss_floor=self.day_state.daily_loss_floor,
            eod_trailing_floor=self.day_state.eod_trailing_floor,
        )
    
    def check_risk(
        self,
        account_state: AccountState,
    ) -> Dict:
        """Perform comprehensive risk check.
        
        Args:
            account_state: Current account state
            
        Returns:
            Dictionary with risk check results
        """
        self.last_check_time = datetime.utcnow()
        
        results = {
            "can_trade": True,
            "checks": {},
        }
        
        # Check kill switch
        if not self.kill_switch.can_trade():
            results["can_trade"] = False
            results["reason"] = "kill_switch_active"
            results["checks"]["kill_switch"] = {"passed": False, "reason": self.kill_switch.reason}
            return results
        
        results["checks"]["kill_switch"] = {"passed": True}
        
        # Check drawdown rules
        if self.day_state:
            drawdown_check = self.drawdown_rules.check_all(
                account_state.equity,
                self.day_state,
            )
            
            results["checks"]["drawdown"] = drawdown_check
            
            if drawdown_check["breached"]:
                results["can_trade"] = False
                results["reason"] = "drawdown_breach"
                
                # Update day state
                self.day_state.can_trade = False
                self.day_state.breach_reason = ", ".join(drawdown_check.get("breach_reasons", []))
                
                # Activate kill switch if configured
                if self.config.get("flatten_on_breach", True):
                    self.kill_switch.activate(f"Drawdown breach: {self.day_state.breach_reason}")
        
        # Check exposure
        exposure_check = self.exposure_manager.check_leverage(
            account_state.position_notional,
            account_state.equity,
        )
        
        results["checks"]["exposure"] = exposure_check
        
        if not exposure_check["within_limit"]:
            results["can_trade"] = False
            results["reason"] = "leverage_limit_exceeded"
        
        # Update account state
        account_state.can_trade = results["can_trade"]
        if not results["can_trade"]:
            account_state.breach_reason = results.get("reason")
        
        return results
    
    def update_eod(self, eod_equity: float) -> None:
        """Update end-of-day state.
        
        Args:
            eod_equity: End-of-day equity
        """
        if self.day_state:
            self.day_state.update_eod_high_water_mark(eod_equity)
            
            logger.info(
                "Updated EOD state",
                eod_equity=eod_equity,
                hwm=self.day_state.eod_high_water_mark,
            )
    
    def reset_for_new_day(self, new_date: datetime, opening_equity: float) -> None:
        """Reset for new trading day.
        
        Args:
            new_date: New date at 00:00 UTC
            opening_equity: Opening equity
        """
        # Preserve EOD high water mark if continuing
        prev_hwm = self.day_state.eod_high_water_mark if self.day_state else opening_equity
        
        self.initialize_day(new_date, opening_equity)
        
        # Carry over HWM if higher
        if prev_hwm > opening_equity:
            self.day_state.eod_high_water_mark = prev_hwm
            self.day_state.eod_trailing_floor = prev_hwm * (1 - self.config["eod_trailing_loss_limit"])
        
        # Reset kill switch if it was for daily breach
        if self.kill_switch.activated and "daily_loss" in (self.kill_switch.reason or ""):
            self.kill_switch.deactivate("system_auto")  # Auto-reset for new day
        
        logger.info(
            "Reset for new trading day",
            date=new_date.isoformat(),
            opening_equity=opening_equity,
        )
    
    def get_status(self) -> Dict:
        """Get current risk status.
        
        Returns:
            Dictionary with risk status
        """
        return {
            "kill_switch": self.kill_switch.check(),
            "day_state": {
                "date": self.day_state.date.isoformat() if self.day_state else None,
                "opening_equity": self.day_state.opening_equity if self.day_state else None,
                "can_trade": self.day_state.can_trade if self.day_state else None,
                "breach_reason": self.day_state.breach_reason if self.day_state else None,
            } if self.day_state else None,
            "last_check": self.last_check_time.isoformat() if self.last_check_time else None,
        }