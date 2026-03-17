"""Configuration management using Pydantic Settings."""
import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseSettings):
    """Database configuration."""
    model_config = SettingsConfigDict(env_prefix="DB_")
    
    url: str = Field(default="sqlite:///btc_alpha.db", description="Primary database URL")
    url_fallback: Optional[str] = Field(default=None, description="Fallback database URL")


class CoinGlassConfig(BaseSettings):
    """CoinGlass API configuration."""
    model_config = SettingsConfigDict(env_prefix="COINGLASS_")
    
    api_key: Optional[str] = Field(default=None, description="CoinGlass API key")
    base_url: str = Field(default="https://open-api.coinglass.com/public")
    rate_limit: int = Field(default=100)
    timeout: int = Field(default=30)
    retry_attempts: int = Field(default=3)
    retry_backoff: float = Field(default=1.0)


class HyperliquidConfig(BaseSettings):
    """Hyperliquid API configuration."""
    model_config = SettingsConfigDict(env_prefix="HYPERLIQUID_")
    
    testnet_url: str = Field(default="https://api.hyperliquid-testnet.xyz")
    mainnet_url: str = Field(default="https://api.hyperliquid.xyz")
    private_key: Optional[str] = Field(default=None)
    public_key: Optional[str] = Field(default=None)
    timeout: int = Field(default=10)
    retry_attempts: int = Field(default=3)
    retry_backoff: float = Field(default=0.5)


class TradingConfig(BaseSettings):
    """Trading configuration."""
    model_config = SettingsConfigDict(env_prefix="")
    
    live_trading_enabled: bool = Field(default=False)
    paper_mode: bool = Field(default=True)
    flatten_on_breach: bool = Field(default=True)
    inference_interval: int = Field(default=3600)
    risk_check_interval: int = Field(default=300)
    utc_reset_hour: int = Field(default=0)
    model_refresh_interval: int = Field(default=86400)


class LogConfig(BaseSettings):
    """Logging configuration."""
    model_config = SettingsConfigDict(env_prefix="LOG_")
    
    level: str = Field(default="INFO")


class Settings(BaseSettings):
    """Main application settings."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    db: DatabaseConfig = Field(default_factory=DatabaseConfig)
    coinglass: CoinGlassConfig = Field(default_factory=CoinGlassConfig)
    hyperliquid: HyperliquidConfig = Field(default_factory=HyperliquidConfig)
    trading: TradingConfig = Field(default_factory=TradingConfig)
    log: LogConfig = Field(default_factory=LogConfig)


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def load_yaml_config(filename: str) -> dict:
    """Load YAML configuration file."""
    config_path = Path(__file__).parent.parent.parent / "config" / filename
    if not config_path.exists():
        return {}
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


# Load YAML configs
ASSETS_CONFIG = load_yaml_config("assets.yaml")
DATA_SOURCES_CONFIG = load_yaml_config("data_sources.yaml")
MODEL_REGISTRY_CONFIG = load_yaml_config("model_registry.yaml")
RISK_LIMITS_CONFIG = load_yaml_config("risk_limits.yaml")
WALK_FORWARD_CONFIG = load_yaml_config("walk_forward.yaml")
LIVE_TRADING_CONFIG = load_yaml_config("live_trading.yaml")