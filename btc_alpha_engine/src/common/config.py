"""Configuration management for BTC Alpha Engine."""
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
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
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")
    
    # Risk
    daily_loss_limit: float = Field(default=0.05, alias="DAILY_LOSS_LIMIT")
    eod_trailing_loss_limit: float = Field(default=0.05, alias="EOD_TRAILING_LOSS_LIMIT")
    max_position_size: float = Field(default=0.10, alias="MAX_POSITION_SIZE")
    max_leverage: float = Field(default=5.0, alias="MAX_LEVERAGE")
    
    # Model
    model_refresh_interval: int = Field(default=86400, alias="MODEL_REFRESH_INTERVAL")
    walk_forward_enabled: bool = Field(default=True, alias="WALK_FORWARD_ENABLED")
    
    # Trading
    inference_interval: int = Field(default=3600, alias="INFERENCE_INTERVAL")
    risk_check_interval: int = Field(default=300, alias="RISK_CHECK_INTERVAL")
    utc_reset_hour: int = Field(default=0, alias="UTC_RESET_HOUR")
    
    @field_validator("live_trading_enabled")
    @classmethod
    def validate_live_trading(cls, v: bool) -> bool:
        """Ensure live trading is explicitly enabled."""
        if v:
            # Additional safety check - require explicit confirmation
            confirmation = os.getenv("LIVE_TRADING_CONFIRMED", "false").lower()
            if confirmation != "true":
                raise ValueError(
                    "Live trading requires LIVE_TRADING_CONFIRMED=true environment variable. "
                    "This is a safety measure to prevent accidental live trading."
                )
        return v
    
    @property
    def is_live_trading_safe(self) -> bool:
        """Check if live trading configuration is safe."""
        if not self.live_trading_enabled:
            return False
        if self.paper_mode:
            return False
        if not self.hyperliquid_private_key or not self.hyperliquid_public_key:
            return False
        return True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


def load_config(config_name: str) -> Dict[str, Any]:
    """Load YAML configuration file.
    
    Args:
        config_name: Name of the config file (without .yaml extension)
        
    Returns:
        Dictionary containing configuration
    """
    config_path = Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def load_data_sources_config() -> Dict[str, Any]:
    """Load data sources configuration."""
    return load_config("data_sources")


def load_model_registry_config() -> Dict[str, Any]:
    """Load model registry configuration."""
    return load_config("model_registry")


def load_risk_limits_config() -> Dict[str, Any]:
    """Load risk limits configuration."""
    return load_config("risk_limits")


def load_walk_forward_config() -> Dict[str, Any]:
    """Load walk-forward configuration."""
    return load_config("walk_forward")


def load_live_trading_config() -> Dict[str, Any]:
    """Load live trading configuration."""
    return load_config("live_trading")


def load_assets_config() -> Dict[str, Any]:
    """Load assets configuration."""
    return load_config("assets")