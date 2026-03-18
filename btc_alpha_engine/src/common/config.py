"""Configuration management for BTC Alpha Engine."""
import os
from pathlib import Path
from typing import Dict, Any, Optional
import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # Database
    db_url: str = Field(default="sqlite:///btc_alpha.db", alias="DB_URL")
    db_url_fallback: str = Field(default="sqlite:///btc_alpha.db", alias="DB_URL_FALLBACK")
    
    # CoinGlass API
    coinglass_api_key: str = Field(default="", alias="COINGLASS_API_KEY")
    
    # Hyperliquid
    hyperliquid_testnet_url: str = Field(
        default="https://api.hyperliquid-testnet.xyz", 
        alias="HYPERLIQUID_TESTNET_URL"
    )
    hyperliquid_mainnet_url: str = Field(
        default="https://api.hyperliquid.xyz", 
        alias="HYPERLIQUID_MAINNET_URL"
    )
    hyperliquid_private_key: str = Field(default="", alias="HYPERLIQUID_PRIVATE_KEY")
    hyperliquid_public_key: str = Field(default="", alias="HYPERLIQUID_PUBLIC_KEY")
    hyperliquid_wallet_address: str = Field(default="", alias="HYPERLIQUID_PUBLIC_KEY")
    
    # Feature Flags
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, alias="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, alias="FLATTEN_ON_BREACH")
    
    # Trading Settings
    initial_capital: float = Field(default=100000.0, alias="INITIAL_CAPITAL")
    symbol: str = Field(default="BTC", alias="SYMBOL")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")
    
    # Model Settings
    model_cache_dir: str = Field(default="./models", alias="MODEL_CACHE_DIR")
    walk_forward_folds: int = Field(default=5, alias="WALK_FORWARD_FOLDS")
    
    # Risk Settings
    daily_loss_limit: float = Field(default=0.05, alias="DAILY_LOSS_LIMIT")
    eod_trailing_loss_limit: float = Field(default=0.05, alias="EOD_TRAILING_LOSS_LIMIT")
    max_position_size: float = Field(default=0.1, alias="MAX_POSITION_SIZE")
    max_leverage: float = Field(default=5.0, alias="MAX_LEVERAGE")
    
    @property
    def is_live_trading_safe(self) -> bool:
        """Check if live trading is safe to enable."""
        return (
            self.live_trading_enabled 
            and not self.paper_mode
            and bool(self.hyperliquid_private_key)
            and bool(self.hyperliquid_public_key)
        )


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load YAML configuration file."""
    config_path = Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def load_data_sources_config() -> Dict[str, Any]:
    """Load data sources configuration."""
    return load_yaml_config("data_sources")


def load_model_registry_config() -> Dict[str, Any]:
    """Load model registry configuration."""
    return load_yaml_config("model_registry")


def load_risk_limits_config() -> Dict[str, Any]:
    """Load risk limits configuration."""
    return load_yaml_config("risk_limits")


def load_walk_forward_config() -> Dict[str, Any]:
    """Load walk-forward configuration."""
    return load_yaml_config("walk_forward")


def load_live_trading_config() -> Dict[str, Any]:
    """Load live trading configuration."""
    return load_yaml_config("live_trading")


def load_assets_config() -> Dict[str, Any]:
    """Load assets configuration."""
    return load_yaml_config("assets")
