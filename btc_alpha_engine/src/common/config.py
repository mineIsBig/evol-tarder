import os
from typing import Dict, Any, List
import yaml
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Database
    db_url: str = Field(default="postgresql://user:password@localhost/btc_alpha", env="DB_URL")
    db_url_fallback: str = Field(default="sqlite:///btc_alpha.db", env="DB_URL_FALLBACK")
    
    # CoinGlass API
    coinglass_api_key: str = Field(default="", env="COINGLASS_API_KEY")
    
    # Hyperliquid
    hyperliquid_testnet_url: str = Field(default="https://api.hyperliquid-testnet.xyz", env="HYPERLIQUID_TESTNET_URL")
    hyperliquid_mainnet_url: str = Field(default="https://api.hyperliquid.xyz", env="HYPERLIQUID_MAINNET_URL")
    hyperliquid_private_key: str = Field(default="", env="HYPERLIQUID_PRIVATE_KEY")
    hyperliquid_public_key: str = Field(default="", env="HYPERLIQUID_PUBLIC_KEY")
    
    # Feature Flags
    live_trading_enabled: bool = Field(default=False, env="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, env="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, env="FLATTEN_ON_BREACH")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


def get_settings() -> Settings:
    return Settings()


def load_yaml_config(file_path: str) -> Dict[str, Any]:
    """Load YAML configuration file."""
    try:
        with open(file_path, "r") as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}


def load_assets_config() -> Dict[str, Any]:
    """Load assets configuration."""
    return load_yaml_config("config/assets.yaml")


def load_data_sources_config() -> Dict[str, Any]:
    """Load data sources configuration."""
    return load_yaml_config("config/data_sources.yaml")


def load_model_registry_config() -> Dict[str, Any]:
    """Load model registry configuration."""
    return load_yaml_config("config/model_registry.yaml")


def load_risk_limits_config() -> Dict[str, Any]:
    """Load risk limits configuration."""
    return load_yaml_config("config/risk_limits.yaml")


def load_walk_forward_config() -> Dict[str, Any]:
    """Load walk forward configuration."""
    return load_yaml_config("config/walk_forward.yaml")


def load_live_trading_config() -> Dict[str, Any]:
    """Load live trading configuration."""
    return load_yaml_config("config/live_trading.yaml")
