"""Logging configuration for BTC Alpha Engine."""
import logging
import sys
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
        level=getattr(logging, settings.log_level),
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
            structlog.processors.JSONRenderer() if settings.log_level == "DEBUG" else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


class LogContext:
    """Context manager for adding context to log messages."""
    
    def __init__(self, **context: Any):
        self.context = context
        self.logger = structlog.get_logger()
    
    def __enter__(self) -> "LogContext":
        self.logger = self.logger.bind(**self.context)
        return self
    
    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        pass
    
    def info(self, msg: str, **kwargs: Any) -> None:
        self.logger.info(msg, **kwargs)
    
    def warning(self, msg: str, **kwargs: Any) -> None:
        self.logger.warning(msg, **kwargs)
    
    def error(self, msg: str, **kwargs: Any) -> None:
        self.logger.error(msg, **kwargs)
    
    def debug(self, msg: str, **kwargs: Any) -> None:
        self.logger.debug(msg, **kwargs)


if __name__ == "__main__":
    configure_logging()
    logger = get_logger(__name__)
    
    logger.info("Test log message", key="value", number=42)
    
    with LogContext(request_id="12345", user="test"):
        logger.info("Message with context")