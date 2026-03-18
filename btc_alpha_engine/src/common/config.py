"""Configuration management for BTC Alpha Engine."""
import os
from pathlib import Path
from typing import Dict, Any, Optional
import yaml
from pydantic import BaseSettings, Field
from dotenv import load_dotenv


# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings from environment variables."""
    
    # Database
    db_url: str = Field(default="sqlite:///btc_alpha.db", env="DB_URL")
    db_url_fallback: str = Field(default="sqlite:///btc_alpha.db", env="DB_URL_FALLBACK")
    
    # CoinGlass API
    coinglass_api_key: Optional[str] = Field(default=None, env="COINGLASS_API_KEY")
    
    # Hyperliquid (Live Trading - DISABLED BY DEFAULT)
    hyperliquid_testnet_url: str = Field(
        default="https://api.hyperliquid-testnet.xyz", 
        env="HYPERLIQUID_TESTNET_URL"
    )
    hyperliquid_mainnet_url: str = Field(
        default="https://api.hyperliquid.xyz", 
        env="HYPERLIQUID_MAINNET_URL"
    )
    hyperliquid_private_key: Optional[str] = Field(default=None, env="HYPERLIQUID_PRIVATE_KEY")
    hyperliquid_public_key: Optional[str] = Field(default=None, env="HYPERLIQUID_PUBLIC_KEY")
    
    # Feature Flags
    live_trading_enabled: bool = Field(default=False, env="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, env="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, env="FLATTEN_ON_BREACH")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load a YAML configuration file."""
    config_path = Path("config") / f"{config_name}.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def load_assets_config() -> Dict[str, Any]:
    """Load assets configuration."""
    return load_yaml_config("assets")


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


def is_live_trading_enabled() -> bool:
    """Check if live trading is enabled."""
    settings = get_settings()
    live_config = load_live_trading_config()
    
    # Both environment variable and config file must be enabled
    return settings.live_trading_enabled and live_config.get("live_trading_enabled", False)


def is_paper_mode() -> bool:
    """Check if running in paper mode."""
    settings = get_settings()
    live_config = load_live_trading_config()
    
    return settings.paper_mode or live_config.get("paper_mode", True)