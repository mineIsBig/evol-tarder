"""Configuration management for BTC Alpha Engine."""
import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # Database
    db_url: str = Field(default="sqlite:///btc_alpha.db", alias="DB_URL")
    db_url_fallback: str = Field(default="sqlite:///btc_alpha.db", alias="DB_URL_FALLBACK")
    
    # CoinGlass API
    coinglass_api_key: Optional[str] = Field(default=None, alias="COINGLASS_API_KEY")
    
    # Hyperliquid
    hyperliquid_testnet_url: str = Field(
        default="https://api.hyperliquid-testnet.xyz", 
        alias="HYPERLIQUID_TESTNET_URL"
    )
    hyperliquid_mainnet_url: str = Field(
        default="https://api.hyperliquid.xyz", 
        alias="HYPERLIQUID_MAINNET_URL"
    )
    hyperliquid_private_key: Optional[str] = Field(default=None, alias="HYPERLIQUID_PRIVATE_KEY")
    hyperliquid_public_key: Optional[str] = Field(default=None, alias="HYPERLIQUID_PUBLIC_KEY")
    
    # Feature Flags - SAFETY FIRST
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, alias="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, alias="FLATTEN_ON_BREACH")
    
    # Trading Parameters
    initial_capital: float = Field(default=100000.0, alias="INITIAL_CAPITAL")
    max_position_pct: float = Field(default=0.1, alias="MAX_POSITION_PCT")
    max_leverage: float = Field(default=5.0, alias="MAX_LEVERAGE")
    
    # Risk Limits
    daily_loss_limit: float = Field(default=0.05, alias="DAILY_LOSS_LIMIT")
    eod_trailing_loss_limit: float = Field(default=0.05, alias="EOD_TRAILING_LOSS_LIMIT")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")
    
    # Model Training
    walk_forward_folds: int = Field(default=5, alias="WALK_FORWARD_FOLDS")
    min_train_samples: int = Field(default=500, alias="MIN_TRAIN_SAMPLES")
    purge_period_hours: int = Field(default=24, alias="PURGE_PERIOD_HOURS")
    embargo_period_hours: int = Field(default=12, alias="EMBARGO_PERIOD_HOURS")
    
    # Scheduler
    inference_interval_seconds: int = Field(default=3600, alias="INFERENCE_INTERVAL_SECONDS")
    risk_check_interval_seconds: int = Field(default=300, alias="RISK_CHECK_INTERVAL_SECONDS")
    utc_reset_hour: int = Field(default=0, alias="UTC_RESET_HOUR")
    
    @property
    def is_live_trading_safe(self) -> bool:
        """Check if live trading is safely enabled."""
        return self.live_trading_enabled and not self.paper_mode
    
    @validator("daily_loss_limit", "eod_trailing_loss_limit")
    @classmethod
    def validate_loss_limits(cls, v: float) -> float:
        """Validate loss limits are reasonable."""
        if v < 0 or v > 1:
            raise ValueError("Loss limits must be between 0 and 1")
        return v


def get_settings() -> Settings:
    """Get application settings singleton."""
    return Settings()


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load YAML configuration file."""
    config_path = Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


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


def load_assets_config() -> Dict[str, Any]:
    """Load assets configuration."""
    return load_yaml_config("assets")