"""Logging configuration for BTC Alpha Engine."""
import logging
import sys
from typing import Any, Dict

import structlog


def setup_logging(log_level: str = "INFO") -> None:
    """Configure structured logging for the application."""
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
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
            structlog.processors.JSONRenderer() if _is_json_logging() else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def _is_json_logging() -> bool:
    """Check if JSON logging is enabled."""
    import os
    return os.getenv("LOG_FORMAT", "console").lower() == "json"


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


def log_event(logger: structlog.stdlib.BoundLogger, event: str, **kwargs: Any) -> None:
    """Log a structured event."""
    logger.info(event, **kwargs)


def log_error(logger: structlog.stdlib.BoundLogger, event: str, error: Exception, **kwargs: Any) -> None:
    """Log an error with context."""
    logger.error(
        event,
        error_type=type(error).__name__,
        error_message=str(error),
        **kwargs
    )


def log_trade(logger: structlog.stdlib.BoundLogger, order_id: str, symbol: str, 
              side: str, quantity: float, price: float, **kwargs: Any) -> None:
    """Log a trade execution."""
    logger.info(
        "trade_executed",
        order_id=order_id,
        symbol=symbol,
        side=side,
        quantity=quantity,
        price=price,
        notional=quantity * price,
        **kwargs
    )


def log_risk_breach(logger: structlog.stdlib.BoundLogger, breach_type: str, 
                    current_equity: float, limit: float, **kwargs: Any) -> None:
    """Log a risk breach event."""
    logger.warning(
        "risk_breach_detected",
        breach_type=breach_type,
        current_equity=current_equity,
        limit=limit,
        breach_amount=current_equity - limit,
        **kwargs
    )


def log_model_prediction(logger: structlog.stdlib.BoundLogger, model_name: str,
                         horizon: int, prediction: float, confidence: float, **kwargs: Any) -> None:
    """Log a model prediction."""
    logger.info(
        "model_prediction",
        model_name=model_name,
        horizon=horizon,
        prediction=prediction,
        confidence=confidence,
        **kwargs
    )
