"""Configuration management for BTC Alpha Engine."""

import os
from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
import yaml


class Settings(BaseSettings):
    """Application settings loaded from environment and config files."""
    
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
    
    # Trading Parameters
    initial_capital: float = Field(default=100000.0, alias="INITIAL_CAPITAL")
    max_position_pct: float = Field(default=0.1, alias="MAX_POSITION_PCT")
    default_leverage: float = Field(default=1.0, alias="DEFAULT_LEVERAGE")
    
    @property
    def is_live_trading(self) -> bool:
        """Check if live trading is enabled."""
        return self.live_trading_enabled and not self.paper_mode


def load_yaml_config(config_path: Path) -> dict:
    """Load YAML configuration file."""
    if not config_path.exists():
        return {}
    with open(config_path, "r") as f:
        return yaml.safe_load(f) or {}


def load_settings() -> Settings:
    """Load application settings."""
    return Settings()


def get_config_dir() -> Path:
    """Get configuration directory."""
    return Path(__file__).parent.parent.parent / "config"


def load_model_config() -> dict:
    """Load model registry configuration."""
    config_path = get_config_dir() / "model_registry.yaml"
    return load_yaml_config(config_path)


def load_risk_config() -> dict:
    """Load risk limits configuration."""
    config_path = get_config_dir() / "risk_limits.yaml"
    return load_yaml_config(config_path)


def load_walk_forward_config() -> dict:
    """Load walk-forward configuration."""
    config_path = get_config_dir() / "walk_forward.yaml"
    return load_yaml_config(config_path)


def load_live_trading_config() -> dict:
    """Load live trading configuration."""
    config_path = get_config_dir() / "live_trading.yaml"
    return load_yaml_config(config_path)


def load_data_sources_config() -> dict:
    """Load data sources configuration."""
    config_path = get_config_dir() / "data_sources.yaml"
    return load_yaml_config(config_path)


def load_assets_config() -> dict:
    """Load assets configuration."""
    config_path = get_config_dir() / "assets.yaml"
    return load_yaml_config(config_path)
