"""Structured logging for BTC Alpha Engine."""
import logging
import sys
import json
from pathlib import Path
from typing import Any, Dict, Optional
import structlog

from src.common.config import get_settings


def configure_logging() -> None:
    """Configure structured logging for the application."""
    settings = get_settings()
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.log_level.upper()),
    )
    
    # Configure structlog
    processors = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    if settings.log_format == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())
    
    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


class ContextLogger:
    """Logger with persistent context for request/operation tracking."""
    
    def __init__(self, logger: structlog.stdlib.BoundLogger, context: Dict[str, Any]):
        self.logger = logger
        self.context = context
    
    def debug(self, msg: str, **kwargs: Any) -> None:
        self.logger.debug(msg, **{**self.context, **kwargs})
    
    def info(self, msg: str, **kwargs: Any) -> None:
        self.logger.info(msg, **{**self.context, **kwargs})
    
    def warning(self, msg: str, **kwargs: Any) -> None:
        self.logger.warning(msg, **{**self.context, **kwargs})
    
    def error(self, msg: str, **kwargs: Any) -> None:
        self.logger.error(msg, **{**self.context, **kwargs})
    
    def critical(self, msg: str, **kwargs: Any) -> None:
        self.logger.critical(msg, **{**self.context, **kwargs})
    
    def bind(self, **kwargs: Any) -> "ContextLogger":
        """Create a new logger with additional context."""
        new_context = {**self.context, **kwargs}
        return ContextLogger(self.logger, new_context)


def get_context_logger(name: str, **context: Any) -> ContextLogger:
    """Get a logger with initial context."""
    logger = get_logger(name)
    return ContextLogger(logger, context)


class TradingLogger:
    """Specialized logger for trading operations with audit trail."""
    
    def __init__(self, logger: structlog.stdlib.BoundLogger):
        self.logger = logger
        self.audit_entries: list = []
    
    def log_signal(
        self,
        timestamp: str,
        symbol: str,
        horizon: int,
        side: str,
        probability: float,
        confidence: float,
        model_name: str,
    ) -> None:
        """Log a trading signal."""
        self.logger.info(
            "trading_signal_generated",
            timestamp=timestamp,
            symbol=symbol,
            horizon=horizon,
            side=side,
            probability=probability,
            confidence=confidence,
            model_name=model_name,
        )
        self._audit("signal", {
            "timestamp": timestamp,
            "symbol": symbol,
            "horizon": horizon,
            "side": side,
            "probability": probability,
        })
    
    def log_order(
        self,
        order_id: str,
        timestamp: str,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float],
        status: str,
    ) -> None:
        """Log an order."""
        self.logger.info(
            "order_submitted",
            order_id=order_id,
            timestamp=timestamp,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            status=status,
        )
        self._audit("order", {
            "order_id": order_id,
            "timestamp": timestamp,
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
            "price": price,
        })
    
    def log_fill(
        self,
        fill_id: str,
        order_id: str,
        timestamp: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        commission: float,
    ) -> None:
        """Log a fill/execution."""
        self.logger.info(
            "order_filled",
            fill_id=fill_id,
            order_id=order_id,
            timestamp=timestamp,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            commission=commission,
        )
        self._audit("fill", {
            "fill_id": fill_id,
            "order_id": order_id,
            "timestamp": timestamp,
            "symbol": symbol,
            "quantity": quantity,
            "price": price,
        })
    
    def log_risk_check(
        self,
        timestamp: str,
        equity: float,
        daily_loss_floor: float,
        eod_trailing_floor: float,
        can_trade: bool,
        breach_reason: Optional[str],
    ) -> None:
        """Log a risk check."""
        self.logger.info(
            "risk_check",
            timestamp=timestamp,
            equity=equity,
            daily_loss_floor=daily_loss_floor,
            eod_trailing_floor=eod_trailing_floor,
            can_trade=can_trade,
            breach_reason=breach_reason,
        )
        if breach_reason:
            self.logger.critical(
                "risk_breach_detected",
                timestamp=timestamp,
                equity=equity,
                breach_reason=breach_reason,
            )
            self._audit("breach", {
                "timestamp": timestamp,
                "equity": equity,
                "breach_reason": breach_reason,
            })
    
    def log_position_change(
        self,
        timestamp: str,
        symbol: str,
        old_side: str,
        new_side: str,
        old_quantity: float,
        new_quantity: float,
        entry_price: float,
    ) -> None:
        """Log a position change."""
        self.logger.info(
            "position_changed",
            timestamp=timestamp,
            symbol=symbol,
            old_side=old_side,
            new_side=new_side,
            old_quantity=old_quantity,
            new_quantity=new_quantity,
            entry_price=entry_price,
        )
        self._audit("position", {
            "timestamp": timestamp,
            "symbol": symbol,
            "new_side": new_side,
            "new_quantity": new_quantity,
        })
    
    def _audit(self, event_type: str, data: Dict[str, Any]) -> None:
        """Add entry to audit trail."""
        self.audit_entries.append({
            "type": event_type,
            "data": data,
        })
    
    def save_audit_trail(self, filepath: Optional[str] = None) -> None:
        """Save audit trail to file."""
        if filepath is None:
            settings = get_settings()
            log_path = Path(settings.log_path)
            log_path.mkdir(parents=True, exist_ok=True)
            filepath = str(log_path / "audit_trail.json")
        
        with open(filepath, "w") as f:
            json.dump(self.audit_entries, f, indent=2, default=str)
        
        self.logger.info("audit_trail_saved", filepath=filepath, entries=len(self.audit_entries))
