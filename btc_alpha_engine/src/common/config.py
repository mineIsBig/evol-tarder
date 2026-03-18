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
    coinglass_api_key: str = Field(default="", env="COINGLASS_API_KEY")
    
    # Hyperliquid
    hyperliquid_testnet_url: str = Field(default="https://api.hyperliquid-testnet.xyz", env="HYPERLIQUID_TESTNET_URL")
    hyperliquid_mainnet_url: str = Field(default="https://api.hyperliquid.xyz", env="HYPERLIQUID_MAINNET_URL")
    hyperliquid_private_key: Optional[str] = Field(default=None, env="HYPERLIQUID_PRIVATE_KEY")
    hyperliquid_public_key: Optional[str] = Field(default=None, env="HYPERLIQUID_PUBLIC_KEY")
    
    # Feature Flags
    live_trading_enabled: bool = Field(default=False, env="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, env="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, env="FLATTEN_ON_BREACH")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # Trading Parameters
    initial_capital: float = Field(default=100000.0, env="INITIAL_CAPITAL")
    max_position_pct: float = Field(default=0.1, env="MAX_POSITION_PCT")
    default_leverage: float = Field(default=1.0, env="DEFAULT_LEVERAGE")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get application settings singleton."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def load_settings() -> Settings:
    """Load and return fresh settings."""
    return Settings()


def load_yaml_config(filename: str) -> Dict[str, Any]:
    """Load YAML configuration file."""
    config_path = Path("config") / filename
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def load_data_sources_config() -> Dict[str, Any]:
    """Load data sources configuration."""
    return load_yaml_config("data_sources.yaml")


def load_model_registry_config() -> Dict[str, Any]:
    """Load model registry configuration."""
    return load_yaml_config("model_registry.yaml")


def load_risk_limits_config() -> Dict[str, Any]:
    """Load risk limits configuration."""
    return load_yaml_config("risk_limits.yaml")


def load_walk_forward_config() -> Dict[str, Any]:
    """Load walk-forward configuration."""
    return load_yaml_config("walk_forward.yaml")


def load_live_trading_config() -> Dict[str, Any]:
    """Load live trading configuration."""
    return load_yaml_config("live_trading.yaml")


def load_assets_config() -> Dict[str, Any]:
    """Load assets configuration."""
    return load_yaml_config("assets.yaml")


def get_project_root() -> Path:
    """Get project root directory."""
    return Path(__file__).parent.parent.parent


def get_data_dir() -> Path:
    """Get data directory."""
    data_dir = get_project_root() / "data"
    data_dir.mkdir(exist_ok=True)
    return data_dir


def get_models_dir() -> Path:
    """Get models directory."""
    models_dir = get_project_root() / "models"
    models_dir.mkdir(exist_ok=True)
    return models_dir


def get_logs_dir() -> Path:
    """Get logs directory."""
    logs_dir = get_project_root() / "logs"
    logs_dir.mkdir(exist_ok=True)
    return logs_dir