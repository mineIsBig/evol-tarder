"""Configuration management using Pydantic Settings."""
import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseSettings):
    """Database configuration."""
    model_config = SettingsConfigDict(env_prefix="DB_")
    
    url: str = Field(default="sqlite:///btc_alpha.db")
    url_fallback: str = Field(default="sqlite:///btc_alpha_fallback.db")
    echo: bool = Field(default=False)
    pool_size: int = Field(default=5)
    max_overflow: int = Field(default=10)


class CoinGlassConfig(BaseSettings):
    """CoinGlass API configuration."""
    model_config = SettingsConfigDict(env_prefix="COINGLASS_")
    
    api_key: Optional[str] = Field(default=None)
    base_url: str = Field(default="https://open-api.coinglass.com/public")
    rate_limit: int = Field(default=100)
    timeout: int = Field(default=30)
    retry_attempts: int = Field(default=3)
    retry_backoff: float = Field(default=1.0)


class HyperliquidConfig(BaseSettings):
    """Hyperliquid exchange configuration."""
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
    initial_capital: float = Field(default=100000.0)
    max_position_pct: float = Field(default=0.1)
    default_leverage: float = Field(default=1.0)


class Settings(BaseSettings):
    """Application settings."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # Environment
    env: str = Field(default="development")
    log_level: str = Field(default="INFO")
    
    # Paths
    model_registry_path: Path = Field(default=Path("./models"))
    checkpoint_path: Path = Field(default=Path("./checkpoints"))
    
    # Sub-configs
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    coinglass: CoinGlassConfig = Field(default_factory=CoinGlassConfig)
    hyperliquid: HyperliquidConfig = Field(default_factory=HyperliquidConfig)
    trading: TradingConfig = Field(default_factory=TradingConfig)


def load_settings() -> Settings:
    """Load application settings from environment."""
    return Settings()
