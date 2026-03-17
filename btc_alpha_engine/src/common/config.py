"""Configuration management for BTC Alpha Engine."""
import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import Field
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
    
    # API Keys
    coinglass_api_key: str = Field(default="", alias="COINGLASS_API_KEY")
    hyperliquid_private_key: str = Field(default="", alias="HYPERLIQUID_PRIVATE_KEY")
    hyperliquid_public_key: str = Field(default="", alias="HYPERLIQUID_PUBLIC_KEY")
    hyperliquid_testnet_url: str = Field(default="https://api.hyperliquid-testnet.xyz", alias="HYPERLIQUID_TESTNET_URL")
    hyperliquid_mainnet_url: str = Field(default="https://api.hyperliquid.xyz", alias="HYPERLIQUID_MAINNET_URL")
    
    # Feature Flags
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, alias="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, alias="FLATTEN_ON_BREACH")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    # Trading Parameters
    initial_capital: float = Field(default=100000.0, alias="INITIAL_CAPITAL")
    max_position_pct: float = Field(default=0.1, alias="MAX_POSITION_PCT")
    max_leverage: float = Field(default=5.0, alias="MAX_LEVERAGE")
    volatility_lookback: int = Field(default=24, alias="VOLATILITY_LOOKBACK")


_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get cached settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def load_settings() -> Settings:
    """Load fresh settings instance."""
    return Settings()


def load_yaml_config(filename: str) -> Dict[str, Any]:
    """Load YAML configuration file."""
    config_path = Path(__file__).parent.parent.parent / "config" / filename
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def load_data_sources_config() -> Dict[str, Any]:
    """Load data sources configuration."""
    return load_yaml_config("data_sources.yaml")


def load_model_registry_config() -> Dict[str, Any]:
    """Load model registry configuration."""
    return load_yaml_config("model_registry.yaml")


def load_risk_limits_config() -> Dict[str, Any]:
    """Load risk limits configuration."""
    return load_yaml_config("risk_limits.yaml")


def load_walk_forward_config() -> Dict[str, Any]:
    """Load walk-forward configuration."""
    return load_yaml_config("walk_forward.yaml")


def load_live_trading_config() -> Dict[str, Any]:
    """Load live trading configuration."""
    return load_yaml_config("live_trading.yaml")


def load_assets_config() -> Dict[str, Any]:
    """Load assets configuration."""
    return load_yaml_config("assets.yaml")