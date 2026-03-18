# Structured logging for BTC Alpha Engine
import logging
import sys
from typing import Any, Dict, Optional
import structlog


def configure_logging(
    log_level: str = "INFO",
    log_format: str = "json",
    enable_console: bool = True,
) -> None:
    """Configure structured logging for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Output format (json or console)
        enable_console: Whether to enable console output
    """
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )
    
    # Configure structlog
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_logger_name,
    ]
    
    if log_format == "json":
        formatter = structlog.processors.JSONRenderer()
    else:
        formatter = structlog.dev.ConsoleRenderer()
    
    structlog.configure(
        processors=shared_processors + [formatter],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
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


class AuditLogger:
    """Audit logger for critical trading events.
    
    Logs all risk breaches, order executions, and system state changes
    with full context for compliance and debugging.
    """
    
    def __init__(self, logger: structlog.stdlib.BoundLogger):
        self.logger = logger.bind(audit=True)
    
    def log_risk_breach(
        self,
        breach_type: str,
        current_equity: float,
        threshold: float,
        reason: str,
        **kwargs: Any
    ) -> None:
        """Log a risk breach event.
        
        Args:
            breach_type: Type of breach (daily_loss, eod_trailing, etc.)
            current_equity: Current account equity
            threshold: Breach threshold that was exceeded
            reason: Detailed reason for the breach
        """
        self.logger.critical(
            "RISK_BREACH",
            breach_type=breach_type,
            current_equity=current_equity,
            threshold=threshold,
            reason=reason,
            **kwargs
        )
    
    def log_order(
        self,
        order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        order_type: str,
        price: Optional[float] = None,
        **kwargs: Any
    ) -> None:
        """Log an order event.
        
        Args:
            order_id: Unique order identifier
            symbol: Trading symbol
            side: Order side (buy/sell)
            quantity: Order quantity
            order_type: Type of order (market/limit/etc.)
            price: Order price (if applicable)
        """
        self.logger.info(
            "ORDER_EVENT",
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            order_type=order_type,
            price=price,
            **kwargs
        )
    
    def log_fill(
        self,
        fill_id: str,
        order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        commission: float,
        **kwargs: Any
    ) -> None:
        """Log a fill/execution event.
        
        Args:
            fill_id: Unique fill identifier
            order_id: Parent order ID
            symbol: Trading symbol
            side: Fill side
            quantity: Filled quantity
            price: Fill price
            commission: Commission paid
        """
        self.logger.info(
            "FILL_EVENT",
            fill_id=fill_id,
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            commission=commission,
            **kwargs
        )
    
    def log_position_change(
        self,
        symbol: str,
        old_side: str,
        new_side: str,
        old_quantity: float,
        new_quantity: float,
        pnl: float,
        **kwargs: Any
    ) -> None:
        """Log a position change event.
        
        Args:
            symbol: Trading symbol
            old_side: Previous position side
            new_side: New position side
            old_quantity: Previous quantity
            new_quantity: New quantity
            pnl: Realized P&L from the change
        """
        self.logger.info(
            "POSITION_CHANGE",
            symbol=symbol,
            old_side=old_side,
            new_side=new_side,
            old_quantity=old_quantity,
            new_quantity=new_quantity,
            pnl=pnl,
            **kwargs
        )
    
    def log_kill_switch(
        self,
        reason: str,
        current_equity: float,
        can_trade: bool,
        **kwargs: Any
    ) -> None:
        """Log a kill switch activation.
        
        Args:
            reason: Reason for kill switch activation
            current_equity: Current account equity
            can_trade: Whether trading is now allowed
        """
        self.logger.critical(
            "KILL_SWITCH_ACTIVATED",
            reason=reason,
            current_equity=current_equity,
            can_trade=can_trade,
            **kwargs
        )
    
    def log_model_event(
        self,
        event_type: str,
        model_name: str,
        horizon: int,
        **kwargs: Any
    ) -> None:
        """Log a model-related event.
        
        Args:
            event_type: Type of event (train, predict, promote, etc.)
            model_name: Name of the model
            horizon: Prediction horizon
        """
        self.logger.info(
            "MODEL_EVENT",
            event_type=event_type,
            model_name=model_name,
            horizon=horizon,
            **kwargs
        )


def get_audit_logger(name: str) -> AuditLogger:
    """Get an audit logger instance.
    
    Args:
        name: Logger name
        
    Returns:
        Configured audit logger
    """
    logger = get_logger(name)
    return AuditLogger(logger)
