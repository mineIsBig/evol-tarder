"""Logging configuration for BTC Alpha Engine."""
import sys
import logging
from pathlib import Path
from typing import Optional
import structlog

from src.common.config import get_settings, get_logs_dir


def configure_logging(log_level: Optional[str] = None) -> None:
    """Configure structured logging for the application."""
    settings = get_settings()
    level = log_level or settings.log_level
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper()),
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
            structlog.processors.JSONRenderer() if settings.live_trading_enabled else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


class TradeLogger:
    """Logger for trade events and risk checks."""
    
    def __init__(self):
        self.logger = get_logger("trading")
        self.logs_dir = get_logs_dir()
        self.trade_log_path = self.logs_dir / "trades.log"
        self.risk_log_path = self.logs_dir / "risk.log"
    
    def log_trade(self, event_type: str, data: dict) -> None:
        """Log a trade event."""
        self.logger.info(
            f"Trade event: {event_type}",
            event_type=event_type,
            **data
        )
    
    def log_risk_check(self, check_type: str, result: dict) -> None:
        """Log a risk check."""
        self.logger.info(
            f"Risk check: {check_type}",
            check_type=check_type,
            **result
        )
    
    def log_breach(self, breach_type: str, details: dict) -> None:
        """Log a risk breach."""
        self.logger.error(
            f"RISK BREACH: {breach_type}",
            breach_type=breach_type,
            **details
        )
    
    def log_signal(self, signal: dict) -> None:
        """Log a trading signal."""
        self.logger.info(
            "Trading signal generated",
            **signal
        )
    
    def log_order(self, order: dict) -> None:
        """Log an order."""
        self.logger.info(
            "Order submitted",
            **order
        )
    
    def log_fill(self, fill: dict) -> None:
        """Log a fill."""
        self.logger.info(
            "Order filled",
            **fill
        )


class ModelLogger:
    """Logger for model training and inference events."""
    
    def __init__(self):
        self.logger = get_logger("models")
    
    def log_training_start(self, model_name: str, horizon: int, fold: int) -> None:
        """Log training start."""
        self.logger.info(
            "Model training started",
            model_name=model_name,
            horizon=horizon,
            fold=fold
        )
    
    def log_training_complete(self, model_name: str, horizon: int, metrics: dict) -> None:
        """Log training completion."""
        self.logger.info(
            "Model training completed",
            model_name=model_name,
            horizon=horizon,
            metrics=metrics
        )
    
    def log_inference(self, model_name: str, prediction: dict) -> None:
        """Log inference."""
        self.logger.debug(
            "Model inference",
            model_name=model_name,
            **prediction
        )
    
    def log_promotion(self, model_name: str, version: str, reason: str) -> None:
        """Log model promotion."""
        self.logger.info(
            "Model promoted to production",
            model_name=model_name,
            version=version,
            reason=reason
        )


class DataLogger:
    """Logger for data ingestion events."""
    
    def __init__(self):
        self.logger = get_logger("data")
    
    def log_ingestion_start(self, source: str, start_time: str, end_time: str) -> None:
        """Log data ingestion start."""
        self.logger.info(
            "Data ingestion started",
            source=source,
            start_time=start_time,
            end_time=end_time
        )
    
    def log_ingestion_complete(self, source: str, records_count: int) -> None:
        """Log data ingestion completion."""
        self.logger.info(
            "Data ingestion completed",
            source=source,
            records_count=records_count
        )
    
    def log_validation_error(self, source: str, error: str) -> None:
        """Log validation error."""
        self.logger.error(
            "Data validation error",
            source=source,
            error=error
        )


# Initialize logging on module import
configure_logging()