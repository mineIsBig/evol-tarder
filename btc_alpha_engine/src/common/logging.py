"""Logging configuration for BTC Alpha Engine."""
import logging
import sys
from typing import Any, Dict, Optional

import structlog

from src.common.config import get_settings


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
            structlog.processors.JSONRenderer() if _is_json_logging() else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def _is_json_logging() -> bool:
    """Check if JSON logging should be used (e.g., in production)."""
    settings = get_settings()
    return settings.log_level.upper() == "PRODUCTION"


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


def log_event(
    logger: structlog.stdlib.BoundLogger,
    event: str,
    level: str = "info",
    **kwargs: Any
) -> None:
    """Log a structured event."""
    log_method = getattr(logger, level.lower(), logger.info)
    log_method(event, **kwargs)


class TradingLogger:
    """Specialized logger for trading events."""
    
    def __init__(self, component: str):
        self.logger = get_logger(f"trading.{component}")
    
    def signal_generated(
        self,
        symbol: str,
        horizon: int,
        side: str,
        probability: float,
        confidence: float,
        model_name: str
    ) -> None:
        """Log signal generation."""
        self.logger.info(
            "signal_generated",
            symbol=symbol,
            horizon=horizon,
            side=side,
            probability=probability,
            confidence=confidence,
            model_name=model_name,
        )
    
    def order_submitted(
        self,
        order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        order_type: str,
        price: Optional[float] = None
    ) -> None:
        """Log order submission."""
        self.logger.info(
            "order_submitted",
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            order_type=order_type,
            price=price,
        )
    
    def order_filled(
        self,
        fill_id: str,
        order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        commission: float
    ) -> None:
        """Log order fill."""
        self.logger.info(
            "order_filled",
            fill_id=fill_id,
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            commission=commission,
        )
    
    def position_update(
        self,
        symbol: str,
        side: str,
        quantity: float,
        entry_price: float,
        unrealized_pnl: float,
        realized_pnl: float
    ) -> None:
        """Log position update."""
        self.logger.info(
            "position_update",
            symbol=symbol,
            side=side,
            quantity=quantity,
            entry_price=entry_price,
            unrealized_pnl=unrealized_pnl,
            realized_pnl=realized_pnl,
        )
    
    def risk_breach(
        self,
        breach_type: str,
        current_equity: float,
        limit_value: float,
        reason: str
    ) -> None:
        """Log risk breach."""
        self.logger.error(
            "risk_breach",
            breach_type=breach_type,
            current_equity=current_equity,
            limit_value=limit_value,
            reason=reason,
        )
    
    def account_snapshot(
        self,
        equity: float,
        cash: float,
        margin_used: float,
        unrealized_pnl: float,
        realized_pnl: float,
        can_trade: bool
    ) -> None:
        """Log account snapshot."""
        self.logger.info(
            "account_snapshot",
            equity=equity,
            cash=cash,
            margin_used=margin_used,
            unrealized_pnl=unrealized_pnl,
            realized_pnl=realized_pnl,
            can_trade=can_trade,
        )
