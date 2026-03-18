"""Logging configuration for the BTC Alpha Engine."""
import logging
import sys
from typing import Any, Dict, Optional
import structlog


def configure_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """Configure structured logging for the application."""
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )
    
    # Configure structlog
    if log_format == "json":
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
                structlog.processors.JSONRenderer(),
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
    else:
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.dev.ConsoleRenderer(),
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )


def get_logger(name: str, **context: Any) -> structlog.stdlib.BoundLogger:
    """Get a structured logger with optional context."""
    logger = structlog.get_logger(name)
    if context:
        logger = logger.bind(**context)
    return logger


class AuditLogger:
    """Audit logger for compliance and risk tracking."""
    
    def __init__(self, logger: structlog.stdlib.BoundLogger):
        self.logger = logger
    
    def log_trade(self, action: str, details: Dict[str, Any]) -> None:
        """Log a trade action."""
        self.logger.info(
            "trade_action",
            action=action,
            **details
        )
    
    def log_risk_event(self, event_type: str, details: Dict[str, Any]) -> None:
        """Log a risk event."""
        self.logger.warning(
            "risk_event",
            event_type=event_type,
            **details
        )
    
    def log_breach(self, breach_type: str, details: Dict[str, Any]) -> None:
        """Log a risk breach."""
        self.logger.error(
            "risk_breach",
            breach_type=breach_type,
            **details
        )
    
    def log_model_action(self, action: str, model_name: str, details: Dict[str, Any]) -> None:
        """Log a model-related action."""
        self.logger.info(
            "model_action",
            action=action,
            model_name=model_name,
            **details
        )
