"""Configuration management for BTC Alpha Engine."""
import os
from functools import lru_cache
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
    
    # Feature Flags
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, alias="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, alias="FLATTEN_ON_BREACH")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    # Initial Capital
    initial_capital: float = Field(default=100000.0, alias="INITIAL_CAPITAL")


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load a YAML configuration file.
    
    Args:
        config_name: Name of the config file (without .yaml extension)
        
    Returns:
        Dictionary containing the configuration
    """
    config_path = Path("config") / f"{config_name}.yaml"
    
    if not config_path.exists():
        # Try with .yml extension
        config_path = Path("config") / f"{config_name}.yml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_name}.yaml")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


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


def get_all_configs() -> Dict[str, Dict[str, Any]]:
    """Load all configuration files."""
    return {
        "assets": load_assets_config(),
        "data_sources": load_data_sources_config(),
        "model_registry": load_model_registry_config(),
        "risk_limits": load_risk_limits_config(),
        "walk_forward": load_walk_forward_config(),
        "live_trading": load_live_trading_config(),
    }


def is_live_trading_enabled() -> bool:
    """Check if live trading is enabled.
    
    Returns True only if both the environment variable and config file allow it.
    """
    settings = get_settings()
    live_config = load_live_trading_config()
    
    # Both must be true
    return settings.live_trading_enabled and live_config.get("live_trading_enabled", False)


def is_paper_mode() -> bool:
    """Check if running in paper mode."""
    settings = get_settings()
    return settings.paper_mode
