"""Configuration management for BTC Alpha Engine."""
import os
from typing import Dict, Any
from pathlib import Path

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings(BaseSettings):
    """Application settings."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Database
    db_url: str = os.getenv("DB_URL", "sqlite:///btc_alpha.db")
    db_url_fallback: str = os.getenv("DB_URL_FALLBACK", "sqlite:///btc_alpha.db")
    
    # CoinGlass API
    coinglass_api_key: str = os.getenv("COINGLASS_API_KEY", "")
    
    # Hyperliquid API
    hyperliquid_testnet_url: str = os.getenv("HYPERLIQUID_TESTNET_URL", "https://api.hyperliquid-testnet.xyz")
    hyperliquid_mainnet_url: str = os.getenv("HYPERLIQUID_MAINNET_URL", "https://api.hyperliquid.xyz")
    hyperliquid_private_key: str = os.getenv("HYPERLIQUID_PRIVATE_KEY", "")
    hyperliquid_public_key: str = os.getenv("HYPERLIQUID_PUBLIC_KEY", "")
    
    # Feature Flags
    live_trading_enabled: bool = os.getenv("LIVE_TRADING_ENABLED", "false").lower() == "true"
    paper_mode: bool = os.getenv("PAPER_MODE", "true").lower() == "true"
    flatten_on_breach: bool = os.getenv("FLATTEN_ON_BREACH", "true").lower() == "true"
    
    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


def get_settings() -> Settings:
    """Get application settings."""
    return Settings()


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load YAML configuration file."""
    config_path = Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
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
    """Load walk forward configuration."""
    return load_yaml_config("walk_forward")


def load_live_trading_config() -> Dict[str, Any]:
    """Load live trading configuration."""
    return load_yaml_config("live_trading")
