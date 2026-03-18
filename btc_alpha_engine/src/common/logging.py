"""Logging configuration for BTC Alpha Engine."""
import logging
import sys
from typing import Any, Dict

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
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if settings.log_level == "INFO" else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Configured logger instance
    """
    return structlog.get_logger(name)


def log_event(event_type: str, **kwargs: Any) -> None:
    """Log a structured event.
    
    Args:
        event_type: Type of event being logged
        **kwargs: Additional event data
    """
    logger = get_logger("events")
    logger.info(event_type, **kwargs)


def log_trade(
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    order_id: str,
    **kwargs: Any
) -> None:
    """Log a trade event.
    
    Args:
        symbol: Trading symbol
        side: Trade side (buy/sell)
        quantity: Trade quantity
        price: Trade price
        order_id: Order identifier
        **kwargs: Additional trade data
    """
    logger = get_logger("trades")
    logger.info(
        "trade_executed",
        symbol=symbol,
        side=side,
        quantity=quantity,
        price=price,
        order_id=order_id,
        **kwargs
    )


def log_signal(
    symbol: str,
    horizon: int,
    side: str,
    confidence: float,
    model_name: str,
    **kwargs: Any
) -> None:
    """Log a signal event.
    
    Args:
        symbol: Trading symbol
        horizon: Prediction horizon
        side: Signal side (long/short/neutral)
        confidence: Signal confidence
        model_name: Model that generated the signal
        **kwargs: Additional signal data
    """
    logger = get_logger("signals")
    logger.info(
        "signal_generated",
        symbol=symbol,
        horizon=horizon,
        side=side,
        confidence=confidence,
        model_name=model_name,
        **kwargs
    )


def log_risk_event(
    event_type: str,
    reason: str,
    **kwargs: Any
) -> None:
    """Log a risk-related event.
    
    Args:
        event_type: Type of risk event (breach, halt, etc.)
        reason: Reason for the event
        **kwargs: Additional risk data
    """
    logger = get_logger("risk")
    logger.warning(
        f"risk_{event_type}",
        reason=reason,
        **kwargs
    )


def log_error(
    error: Exception,
    context: Dict[str, Any] = None
) -> None:
    """Log an error with context.
    
    Args:
        error: Exception that occurred
        context: Additional context about the error
    """
    logger = get_logger("errors")
    logger.error(
        "error_occurred",
        error_type=type(error).__name__,
        error_message=str(error),
        context=context or {}
    )
