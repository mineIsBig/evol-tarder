"""Structured logging configuration for BTC Alpha Engine."""
import json
import logging
import sys
from datetime import datetime
from typing import Any, Dict, Optional

import structlog


def configure_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """Configure structured logging for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Output format (json, console)
    """    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )
    
    # Configure structlog processors
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.stdlib.ExtraAdder(),
    ]
    
    if log_format == "json":
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    else:
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True),
        ]
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Structured logger instance
    """    return structlog.get_logger(name)


class AuditLogger:
    """Audit logger for critical operations (trades, risk events, etc.)."""
    
    def __init__(self, logger: structlog.BoundLogger):
        self.logger = logger.bind(audit=True)
    
    def log_trade(self, order_id: str, symbol: str, side: str, 
                  quantity: float, price: float, **kwargs) -> None:
        """Log a trade execution."""
        self.logger.info(
            "trade_executed",
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            **kwargs
        )
    
    def log_risk_breach(self, breach_type: str, equity: float, 
                        threshold: float, **kwargs) -> None:
        """Log a risk breach event."""
        self.logger.warning(
            "risk_breach",
            breach_type=breach_type,
            equity=equity,
            threshold=threshold,
            **kwargs
        )
    
    def log_position_change(self, symbol: str, old_side: str, new_side: str,
                           old_qty: float, new_qty: float, **kwargs) -> None:
        """Log a position change."""
        self.logger.info(
            "position_change",
            symbol=symbol,
            old_side=old_side,
            new_side=new_side,
            old_quantity=old_qty,
            new_quantity=new_qty,
            **kwargs
        )
    
    def log_signal(self, model_name: str, horizon: int, side: str,
                   probability: float, confidence: float, **kwargs) -> None:
        """Log a trading signal."""
        self.logger.info(
            "signal_generated",
            model_name=model_name,
            horizon=horizon,
            side=side,
            probability=probability,
            confidence=confidence,
            **kwargs
        )


def get_audit_logger(name: str) -> AuditLogger:
    """Get an audit logger instance."""
    return AuditLogger(get_logger(name))
