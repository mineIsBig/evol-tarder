"""Configuration management for BTC Alpha Engine."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseSettings):
    """Database configuration."""
    
    model_config = SettingsConfigDict(env_prefix="DATABASE_")
    
    url: str = Field(default="sqlite:///./btc_alpha_engine.db")
    
    @validator("url")
    def validate_url(cls, v: str) -> str:
        if not v:
            return "sqlite:///./btc_alpha_engine.db"
        return v
    
    @property
    def is_postgres(self) -> bool:
        return self.url.startswith("postgresql")
    
    @property
    def is_sqlite(self) -> bool:
        return self.url.startswith("sqlite")


class CoinGlassConfig(BaseSettings):
    """CoinGlass API configuration."""
    
    model_config = SettingsConfigDict(env_prefix="COINGLASS_")
    
    api_key: Optional[str] = Field(default=None)
    api_url: str = Field(default="https://open-api.coinglass.com/public/v2")
    rate_limit_per_minute: int = Field(default=60)
    rate_limit_per_second: int = Field(default=2)
    max_retries: int = Field(default=3)
    retry_delay_seconds: float = Field(default=1.0)
    retry_backoff_multiplier: float = Field(default=2.0)


class HyperliquidConfig(BaseSettings):
    """Hyperliquid exchange configuration."""
    
    model_config = SettingsConfigDict(env_prefix="HYPERLIQUID_")
    
    api_url: str = Field(default="https://api.hyperliquid.xyz")
    ws_url: str = Field(default="wss://api.hyperliquid.xyz/ws")
    wallet_address: Optional[str] = Field(default=None)
    private_key: Optional[str] = Field(default=None)


class TradingConfig(BaseSettings):
    """Trading configuration."""
    
    model_config = SettingsConfigDict(env_prefix="")
    
    live_trading_enabled: bool = Field(default=False)
    paper_mode: bool = Field(default=True)
    flatten_on_breach: bool = Field(default=True)
    default_symbol: str = Field(default="BTC")
    default_timeframe: str = Field(default="1h")
    initial_capital_usd: float = Field(default=100000.0)
    max_position_size_usd: float = Field(default=10000.0)
    max_leverage: float = Field(default=3.0)


class RiskConfig(BaseSettings):
    """Risk management configuration."""
    
    model_config = SettingsConfigDict(env_prefix="")
    
    daily_loss_limit_pct: float = Field(default=0.05)
    eod_trailing_loss_limit_pct: float = Field(default=0.05)
    max_drawdown_pct: float = Field(default=0.15)
    position_size_pct_of_equity: float = Field(default=0.10)


class LoggingConfig(BaseSettings):
    """Logging configuration."""
    
    model_config = SettingsConfigDict(env_prefix="LOG_")
    
    level: str = Field(default="INFO")
    format: str = Field(default="json")
    file: Optional[str] = Field(default=None)


class ModelConfig(BaseSettings):
    """Model configuration."""
    
    model_config = SettingsConfigDict(env_prefix="MODEL_")
    
    cache_dir: str = Field(default="./models")
    retraining_interval_hours: int = Field(default=24)
    walk_forward_window_days: int = Field(default=30)
    min_sharpe_ratio: float = Field(default=0.5)


class SchedulerConfig(BaseSettings):
    """Scheduler configuration."""
    
    model_config = SettingsConfigDict(env_prefix="SCHEDULER_")
    
    timezone: str = Field(default="UTC")
    data_refresh_interval_minutes: int = Field(default=60)
    risk_check_interval_seconds: int = Field(default=30)


class Settings(BaseSettings):
    """Main application settings."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Component configs
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    coinglass: CoinGlassConfig = Field(default_factory=CoinGlassConfig)
    hyperliquid: HyperliquidConfig = Field(default_factory=HyperliquidConfig)
    trading: TradingConfig = Field(default_factory=TradingConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    model: ModelConfig = Field(default_factory=ModelConfig)
    scheduler: SchedulerConfig = Field(default_factory=SchedulerConfig)
    
    # Feature flags
    debug: bool = Field(default=False)
    testing: bool = Field(default=False)
    mock_external_apis: bool = Field(default=False)
    enable_evolutionary_search: bool = Field(default=True)
    enable_sequence_models: bool = Field(default=False)
    enable_telemetry: bool = Field(default=True)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


def load_yaml_config(config_name: str) -> dict[str, Any]:
    """Load a YAML configuration file from the config directory."""
    config_path = Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


# Global settings instance
settings = get_settings()