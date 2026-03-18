# Configuration management for BTC Alpha Engine
import os
from pathlib import Path
from typing import Optional, Dict, Any
import yaml
from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    
    # Database
    db_url: str = Field(default="sqlite:///./btc_alpha.db", alias="DB_URL")
    db_url_fallback: str = Field(default="sqlite:///./btc_alpha.db", alias="DB_URL_FALLBACK")
    
    # CoinGlass API
    coinglass_api_key: Optional[str] = Field(default=None, alias="COINGLASS_API_KEY")
    coinglass_base_url: str = Field(
        default="https://open-api.coinglass.com/public", 
        alias="COINGLASS_BASE_URL"
    )
    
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
    
    # Trading Configuration
    initial_capital: float = Field(default=100000.0, alias="INITIAL_CAPITAL")
    max_position_size_pct: float = Field(default=0.1, alias="MAX_POSITION_SIZE_PCT")
    max_leverage: float = Field(default=5.0, alias="MAX_LEVERAGE")
    
    # Risk Limits
    daily_loss_limit_pct: float = Field(default=0.05, alias="DAILY_LOSS_LIMIT_PCT")
    eod_trailing_loss_limit_pct: float = Field(default=0.05, alias="EOD_TRAILING_LOSS_LIMIT_PCT")
    
    # Model Configuration
    model_refresh_interval_hours: int = Field(default=24, alias="MODEL_REFRESH_INTERVAL_HOURS")
    walk_forward_scoring: str = Field(default="sharpe", alias="WALK_FORWARD_SCORING")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")
    
    # Scheduler
    scheduler_timezone: str = Field(default="UTC", alias="SCHEDULER_TIMEZONE")
    
    # Research/Backtesting
    backtest_start_date: str = Field(default="2023-01-01", alias="BACKTEST_START_DATE")
    backtest_end_date: str = Field(default="2024-01-01", alias="BACKTEST_END_DATE")
    transaction_cost_bps: float = Field(default=5.0, alias="TRANSACTION_COST_BPS")
    slippage_bps: float = Field(default=1.0, alias="SLIPPAGE_BPS")
    
    @validator("live_trading_enabled")
    def validate_live_trading(cls, v: bool) -> bool:
        """Ensure live trading is explicitly enabled."""
        if v:
            # Check for required credentials
            private_key = os.getenv("HYPERLIQUID_PRIVATE_KEY")
            public_key = os.getenv("HYPERLIQUID_PUBLIC_KEY")
            if not private_key or not public_key:
                raise ValueError(
                    "LIVE_TRADING_ENABLED=true requires HYPERLIQUID_PRIVATE_KEY "
                    "and HYPERLIQUID_PUBLIC_KEY to be set"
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
    
    @property
    def hyperliquid_url(self) -> str:
        """Get appropriate Hyperliquid URL based on mode."""
        if self.paper_mode or not self.live_trading_enabled:
            return self.hyperliquid_testnet_url
        return self.hyperliquid_mainnet_url


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load YAML configuration file.
    
    Args:
        config_name: Name of config file (without .yaml extension)
        
    Returns:
        Dictionary containing configuration
    """
    config_path = Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def reload_settings() -> Settings:
    """Reload settings from environment (useful for testing)."""
    global _settings
    _settings = Settings()
    return _settings
