"""Logging configuration for BTC Alpha Engine."""

import logging
import sys
from typing import Any, Dict, Optional

import structlog


def configure_logging(log_level: str = "INFO", json_format: bool = False) -> None:
    """Configure structured logging.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        json_format: Whether to output JSON format
    """
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )
    
    # Configure structlog
    shared_processors: list = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    if json_format:
        # JSON output for production
        structlog.configure(
            processors=shared_processors + [structlog.processors.JSONRenderer()],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
    else:
        # Console output for development
        structlog.configure(
            processors=shared_processors + [
                structlog.dev.ConsoleRenderer(colors=True)
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger.
    
    Args:
        name: Logger name
        
    Returns:
        Structured logger instance
    """
    return structlog.get_logger(name)


class LogContext:
    """Context manager for adding context to logs."""
    
    def __init__(self, **context: Any):
        self.context = context
        self.logger = structlog.get_logger()
    
    def __enter__(self) -> structlog.stdlib.BoundLogger:
        self.logger = self.logger.bind(**self.context)
        return self.logger
    
    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        # Unbind context (structlog handles this automatically)
        pass


def log_event(
    logger: structlog.stdlib.BoundLogger,
    event: str,
    level: str = "info",
    **kwargs: Any
) -> None:
    """Log an event with structured data.
    
    Args:
        logger: Logger instance
        event: Event description
        level: Log level
        **kwargs: Additional context data
    """
    log_method = getattr(logger, level.lower())
    log_method(event, **kwargs)


class TradingLogger:
    """Specialized logger for trading events."""
    
    def __init__(self, name: str = "trading"):
        self.logger = get_logger(name)
    
    def log_signal(
        self,
        timestamp: str,
        horizon: str,
        side: str,
        confidence: float,
        model_id: str,
        **kwargs: Any
    ) -> None:
        """Log a trading signal."""
        self.logger.info(
            "trading_signal",
            timestamp=timestamp,
            horizon=horizon,
            side=side,
            confidence=confidence,
            model_id=model_id,
            **kwargs
        )
    
    def log_order(
        self,
        order_id: str,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float],
        status: str,
        **kwargs: Any
    ) -> None:
        """Log an order event."""
        self.logger.info(
            "order_event",
            order_id=order_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            status=status,
            **kwargs
        )
    
    def log_fill(
        self,
        order_id: str,
        fill_qty: float,
        fill_price: float,
        fee: float,
        **kwargs: Any
    ) -> None:
        """Log a fill event."""
        self.logger.info(
            "fill_event",
            order_id=order_id,
            fill_qty=fill_qty,
            fill_price=fill_price,
            fee=fee,
            **kwargs
        )
    
    def log_risk_breach(
        self,
        breach_type: str,
        current_equity: float,
        threshold: float,
        reason: str,
        **kwargs: Any
    ) -> None:
        """Log a risk breach event."""
        self.logger.error(
            "risk_breach",
            breach_type=breach_type,
            current_equity=current_equity,
            threshold=threshold,
            reason=reason,
            **kwargs
        )
    
    def log_account_snapshot(
        self,
        timestamp: str,
        equity: float,
        cash: float,
        margin_used: float,
        open_pnl: float,
        can_trade: bool,
        **kwargs: Any
    ) -> None:
        """Log account state snapshot."""
        self.logger.info(
            "account_snapshot",
            timestamp=timestamp,
            equity=equity,
            cash=cash,
            margin_used=margin_used,
            open_pnl=open_pnl,
            can_trade=can_trade,
            **kwargs
        )