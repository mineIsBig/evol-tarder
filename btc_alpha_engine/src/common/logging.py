"""Logging configuration for BTC Alpha Engine."""
import logging
import sys
from typing import Any, Dict, Optional

import structlog


def configure_logging(
    level: str = "INFO",
    format_type: str = "json",
) -> None:
    """Configure structured logging for the application."""
    
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )
    
    # Configure structlog processors based on format type
    if format_type == "json":
        processors = [
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer(),
        ]
    else:
        processors = [
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.dev.ConsoleRenderer(),
        ]
    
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


class AuditLogger:
    """Audit logger for trading actions."""
    
    def __init__(self, logger: structlog.stdlib.BoundLogger):
        self.logger = logger.bind(audit=True)
    
    def log_signal(
        self,
        timestamp: str,
        symbol: str,
        horizon: int,
        side: int,
        probability: float,
        model_name: str,
    ) -> None:
        """Log a trading signal."""
        self.logger.info(
            "signal_generated",
            timestamp=timestamp,
            symbol=symbol,
            horizon=horizon,
            side=side,
            probability=probability,
            model_name=model_name,
        )
    
    def log_order(
        self,
        order_id: str,
        timestamp: str,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float],
    ) -> None:
        """Log an order."""
        self.logger.info(
            "order_placed",
            order_id=order_id,
            timestamp=timestamp,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
        )
    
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
        """Log a fill."""
        self.logger.info(
            "fill_recorded",
            fill_id=fill_id,
            order_id=order_id,
            timestamp=timestamp,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            commission=commission,
        )
    
    def log_risk_breach(
        self,
        timestamp: str,
        breach_type: str,
        reason: str,
        equity: float,
        floor: float,
    ) -> None:
        """Log a risk breach."""
        self.logger.warning(
            "risk_breach",
            timestamp=timestamp,
            breach_type=breach_type,
            reason=reason,
            equity=equity,
            floor=floor,
        )
    
    def log_position_change(
        self,
        timestamp: str,
        symbol: str,
        old_side: str,
        new_side: str,
        old_quantity: float,
        new_quantity: float,
        reason: str,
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
            reason=reason,
        )
