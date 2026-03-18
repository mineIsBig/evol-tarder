"""Logging configuration for BTC Alpha Engine."""
import logging
import sys
from typing import Any, Dict, Optional

import structlog


def configure_logging(
    level: str = "INFO",
    json_format: bool = False,
    log_file: Optional[str] = None
) -> None:
    """Configure structured logging.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        json_format: Whether to use JSON formatting
        log_file: Optional file path for logging
    """
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper()),
    )
    
    # Configure structlog processors
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.stdlib.ExtraAdder(),
    ]
    
    if json_format:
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
            getattr(logging, level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Add file handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, level.upper()))
        logging.getLogger().addHandler(file_handler)


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Structured logger instance
    """
    return structlog.get_logger(name)


class AuditLogger:
    """Audit logger for critical operations."""
    
    def __init__(self, logger: structlog.BoundLogger):
        self.logger = logger
    
    def log_trade(self, action: str, details: Dict[str, Any]) -> None:
        """Log a trade action."""
        self.logger.info(
            "trade_action",
            action=action,
            **details
        )
    
    def log_risk_event(self, event_type: str, details: Dict[str, Any]) -> None:
        """Log a risk management event."""
        self.logger.warning(
            "risk_event",
            event_type=event_type,
            **details
        )
    
    def log_breach(self, breach_type: str, details: Dict[str, Any]) -> None:
        """Log a risk limit breach."""
        self.logger.error(
            "risk_breach",
            breach_type=breach_type,
            **details
        )
    
    def log_model_event(self, event_type: str, model_name: str, details: Dict[str, Any]) -> None:
        """Log a model-related event."""
        self.logger.info(
            "model_event",
            event_type=event_type,
            model_name=model_name,
            **details
        )
