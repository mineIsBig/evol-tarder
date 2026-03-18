"""Structured logging for BTC Alpha Engine."""
import structlog
import logging
import sys
from typing import Any, Dict, Optional
from datetime import datetime

from .config import get_settings


def setup_logging() -> None:
    """Set up structured logging."""
    settings = get_settings()
    
    # Configure standard logging
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)]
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
            structlog.stdlib.render_to_log_kwargs,
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> Any:
    """Get a structured logger instance."""
    settings = get_settings()
    
    if settings.log_format.lower() == "json":
        # Return structlog logger
        return structlog.get_logger(name)
    else:
        # Return standard logger
        return logging.getLogger(name)


def log_event(
    logger: Any,
    event_type: str,
    message: str,
    level: str = "info",
    **kwargs: Any
) -> None:
    """Log an event with structured data."""
    log_data = {
        "event_type": event_type,
        "message": message,
        "timestamp": datetime.utcnow().isoformat(),
        **kwargs
    }
    
    log_func = getattr(logger, level.lower(), logger.info)
    if hasattr(logger, "msg"):
        # Structlog logger
        log_func(message, **log_data)
    else:
        # Standard logger
        log_func(f"{message} | {log_data}")
