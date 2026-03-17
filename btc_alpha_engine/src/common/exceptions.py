"""Custom exceptions for BTC Alpha Engine."""


class BTCAlphaEngineError(Exception):
    """Base exception for all BTC Alpha Engine errors."""
    pass


class ConfigurationError(BTCAlphaEngineError):
    """Configuration error."""
    pass


class DatabaseError(BTCAlphaEngineError):
    """Database error."""
    pass


class DataSourceError(BTCAlphaEngineError):
    """Data source error."""
    pass


class CoinGlassAPIError(DataSourceError):
    """CoinGlass API error."""
    pass


class HyperliquidAPIError(DataSourceError):
    """Hyperliquid API error."""
    pass


class ValidationError(BTCAlphaEngineError):
    """Data validation error."""
    pass


class ModelError(BTCAlphaEngineError):
    """Model error."""
    pass


class TrainingError(ModelError):
    """Model training error."""
    pass


class PredictionError(ModelError):
    """Model prediction error."""
    pass


class RiskError(BTCAlphaEngineError):
    """Risk management error."""
    pass


class RiskBreachError(RiskError):
    """Risk breach error."""
    pass


class ExecutionError(BTCAlphaEngineError):
    """Order execution error."""
    pass


class OrderError(ExecutionError):
    """Order error."""
    pass


class PositionError(ExecutionError):
    """Position error."""
    pass


class KillSwitchError(BTCAlphaEngineError):
    """Kill switch triggered error."""
    pass