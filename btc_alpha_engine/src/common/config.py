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
    db_url: Optional[str] = Field(default=None, alias="DB_URL")
    db_url_fallback: str = Field(default="sqlite:///./btc_alpha.db", alias="DB_URL_FALLBACK")
    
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
    hyperliquid_wallet_address: Optional[str] = Field(default=None, alias="HYPERLIQUID_WALLET_ADDRESS")
    
    # Feature Flags - SAFETY FIRST
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, alias="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, alias="FLATTEN_ON_BREACH")
    
    # Trading Parameters
    initial_capital: float = Field(default=100000.0, alias="INITIAL_CAPITAL")
    max_position_pct: float = Field(default=0.1, alias="MAX_POSITION_PCT")
    max_leverage: float = Field(default=5.0, alias="MAX_LEVERAGE")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")
    
    # Intervals (in seconds)
    model_refresh_interval: int = Field(default=86400, alias="MODEL_REFRESH_INTERVAL")
    inference_interval: int = Field(default=3600, alias="INFERENCE_INTERVAL")
    risk_check_interval: int = Field(default=300, alias="RISK_CHECK_INTERVAL")
    utc_reset_hour: int = Field(default=0, alias="UTC_RESET_HOUR")
    
    @property
    def is_live_trading_safe(self) -> bool:
        """Check if live trading is safe to enable."""
        # Live trading requires explicit enabling AND valid credentials
        if not self.live_trading_enabled:
            return False
        if not self.hyperliquid_private_key:
            return False
        if not self.hyperliquid_wallet_address:
            return False
        return True
    
    def get_db_url(self) -> str:
        """Get database URL with fallback."""
        return self.db_url or self.db_url_fallback


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load YAML configuration file.
    
    Args:
        config_name: Name of the config file (without .yaml extension)
        
    Returns:
        Dictionary containing configuration
    """    config_path = Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


@lru_cache()
def get_assets_config() -> Dict[str, Any]:
    """Get assets configuration."""
    return load_yaml_config("assets")


@lru_cache()
def get_data_sources_config() -> Dict[str, Any]:
    """Get data sources configuration."""
    return load_yaml_config("data_sources")


@lru_cache()
def get_model_registry_config() -> Dict[str, Any]:
    """Get model registry configuration."""
    return load_yaml_config("model_registry")


@lru_cache()
def get_risk_limits_config() -> Dict[str, Any]:
    """Get risk limits configuration."""
    return load_yaml_config("risk_limits")


@lru_cache()
def get_walk_forward_config() -> Dict[str, Any]:
    """Get walk-forward validation configuration."""
    return load_yaml_config("walk_forward")


@lru_cache()
def get_live_trading_config() -> Dict[str, Any]:
    """Get live trading configuration."""
    return load_yaml_config("live_trading")


def reload_settings() -> Settings:
    """Reload settings from environment (useful for testing)."""
    get_settings.cache_clear()
    return get_settings()
