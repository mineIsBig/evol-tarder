"""
Configuration management for BTC Alpha Engine.
"""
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
    
    # Feature Flags
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, alias="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, alias="FLATTEN_ON_BREACH")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    @field_validator("live_trading_enabled", mode="before")
    @classmethod
    def validate_live_trading(cls, v: Any) -> bool:
        """Ensure live trading is explicitly enabled."""
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes", "on")
        return bool(v)
    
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


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load a YAML configuration file from the config directory."""
    config_path = Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


def get_db_url() -> str:
    """Get database URL with fallback logic."""
    settings = get_settings()
    
    # Try primary URL first
    if settings.db_url:
        # Test if PostgreSQL URL is valid
        if settings.db_url.startswith("postgresql://"):
            return settings.db_url
        elif settings.db_url.startswith("sqlite://"):
            return settings.db_url
    
    # Fall back to SQLite
    return settings.db_url_fallback
