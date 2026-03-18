"""Configuration management for BTC Alpha Engine."""
import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic_settings import BaseSettings
from pydantic import Field, validator


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load YAML configuration file."""
    config_path = Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f) or {}


class Settings(BaseSettings):
    """Application settings from environment variables."""
    
    # Database
    db_url: str = Field(default="postgresql://user:password@localhost:5432/btc_alpha", env="DB_URL")
    db_url_fallback: str = Field(default="sqlite:///btc_alpha.db", env="DB_URL_FALLBACK")
    
    # CoinGlass API
    coinglass_api_key: Optional[str] = Field(default=None, env="COINGLASS_API_KEY")
    
    # Hyperliquid
    hyperliquid_testnet_url: str = Field(
        default="https://api.hyperliquid-testnet.xyz", env="HYPERLIQUID_TESTNET_URL"
    )
    hyperliquid_mainnet_url: str = Field(
        default="https://api.hyperliquid.xyz", env="HYPERLIQUID_MAINNET_URL"
    )
    hyperliquid_private_key: Optional[str] = Field(default=None, env="HYPERLIQUID_PRIVATE_KEY")
    hyperliquid_public_key: Optional[str] = Field(default=None, env="HYPERLIQUID_PUBLIC_KEY")
    hyperliquid_wallet_address: Optional[str] = Field(default=None, env="HYPERLIQUID_WALLET_ADDRESS")
    
    # Feature Flags
    live_trading_enabled: bool = Field(default=False, env="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, env="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, env="FLATTEN_ON_BREACH")
    
    # Trading
    initial_capital: float = Field(default=100000.0, env="INITIAL_CAPITAL")
    max_leverage: float = Field(default=5.0, env="MAX_LEVERAGE")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT")
    
    # Model
    model_refresh_interval_hours: int = Field(default=24, env="MODEL_REFRESH_INTERVAL_HOURS")
    walk_forward_folds: int = Field(default=5, env="WALK_FORWARD_FOLDS")
    
    # Risk
    daily_loss_limit: float = Field(default=0.05, env="DAILY_LOSS_LIMIT")
    eod_trailing_loss_limit: float = Field(default=0.05, env="EOD_TRAILING_LOSS_LIMIT")
    max_position_pct: float = Field(default=0.10, env="MAX_POSITION_PCT")
    
    @validator("live_trading_enabled", pre=True)
    def validate_live_trading(cls, v: Any) -> bool:
        """Validate live trading flag."""
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return bool(v)
    
    @validator("paper_mode", pre=True)
    def validate_paper_mode(cls, v: Any) -> bool:
        """Validate paper mode flag."""
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return bool(v)
    
    @validator("flatten_on_breach", pre=True)
    def validate_flatten_on_breach(cls, v: Any) -> bool:
        """Validate flatten on breach flag."""
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return bool(v)
    
    @property
    def is_live_trading_safe(self) -> bool:
        """Check if live trading is safely enabled."""
        # Only allow live trading if explicitly enabled AND paper mode is disabled
        return self.live_trading_enabled and not self.paper_mode
    
    class Config:
        env_file = ".env"
        case_sensitive = False


def get_settings() -> Settings:
    """Get application settings."""
    return Settings()


def load_assets_config() -> Dict[str, Any]:
    """Load assets configuration."""
    return load_yaml_config("assets")


def load_data_sources_config() -> Dict[str, Any]:
    """Load data sources configuration."""
    return load_yaml_config("data_sources")


def load_model_registry_config() -> Dict[str, Any]:
    """Load model registry configuration."""
    return load_yaml_config("model_registry")


def load_risk_limits_config() -> Dict[str, Any]:
    """Load risk limits configuration."""
    return load_yaml_config("risk_limits")


def load_walk_forward_config() -> Dict[str, Any]:
    """Load walk-forward configuration."""
    return load_yaml_config("walk_forward")


def load_live_trading_config() -> Dict[str, Any]:
    """Load live trading configuration."""
    return load_yaml_config("live_trading")
