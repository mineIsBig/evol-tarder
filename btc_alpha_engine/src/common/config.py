"""Configuration management for BTC Alpha Engine."""

import os
from pathlib import Path
from typing import Optional
from pydantic import Field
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
    
    # API Keys
    coinglass_api_key: Optional[str] = Field(default=None, alias="COINGLASS_API_KEY")
    hyperliquid_private_key: Optional[str] = Field(default=None, alias="HYPERLIQUID_PRIVATE_KEY")
    hyperliquid_public_key: Optional[str] = Field(default=None, alias="HYPERLIQUID_PUBLIC_KEY")
    hyperliquid_testnet_url: str = Field(
        default="https://api.hyperliquid-testnet.xyz",
        alias="HYPERLIQUID_TESTNET_URL"
    )
    hyperliquid_mainnet_url: str = Field(
        default="https://api.hyperliquid.xyz",
        alias="HYPERLIQUID_MAINNET_URL"
    )
    
    # Feature Flags
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, alias="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, alias="FLATTEN_ON_BREACH")
    
    # Trading Parameters
    initial_capital: float = Field(default=100000.0, alias="INITIAL_CAPITAL")
    max_position_pct: float = Field(default=0.1, alias="MAX_POSITION_PCT")
    default_leverage: float = Field(default=1.0, alias="DEFAULT_LEVERAGE")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    @property
    def is_live_trading_enabled(self) -> bool:
        """Check if live trading is enabled (requires explicit opt-in)."""
        return self.live_trading_enabled and not self.paper_mode
    
    @property
    def has_hyperliquid_auth(self) -> bool:
        """Check if Hyperliquid credentials are configured."""
        return bool(
            self.hyperliquid_private_key and self.hyperliquid_public_key
        )


def load_settings(config_path: Optional[Path] = None) -> Settings:
    """Load settings from environment and optional config file."""
    if config_path and config_path.exists():
        # Load from specific config file
        return Settings(_env_file=config_path)
    return Settings()


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create global settings instance."""
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings
