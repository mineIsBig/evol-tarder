"""Configuration management for BTC Alpha Engine."""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseSettings):
    """Database configuration."""
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False)
    
    db_url: str = Field(default="sqlite:///btc_alpha.db", alias="DB_URL")
    db_url_fallback: str = Field(default="sqlite:///btc_alpha.db", alias="DB_URL_FALLBACK")
    
    def get_effective_url(self) -> str:
        """Get effective database URL with fallback."""
        try:
            # Test if primary URL works
            return self.db_url
        except Exception:
            return self.db_url_fallback


class CoinGlassConfig(BaseSettings):
    """CoinGlass API configuration."""
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False)
    
    api_key: Optional[str] = Field(default=None, alias="COINGLASS_API_KEY")
    base_url: str = "https://open-api.coinglass.com/public"
    rate_limit: int = 100
    timeout: int = 30
    retry_attempts: int = 3
    retry_backoff: float = 1.0


class HyperliquidConfig(BaseSettings):
    """Hyperliquid API configuration."""
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False)
    
    testnet_url: str = Field(default="https://api.hyperliquid-testnet.xyz", alias="HYPERLIQUID_TESTNET_URL")
    mainnet_url: str = Field(default="https://api.hyperliquid.xyz", alias="HYPERLIQUID_MAINNET_URL")
    private_key: Optional[str] = Field(default=None, alias="HYPERLIQUID_PRIVATE_KEY")
    public_key: Optional[str] = Field(default=None, alias="HYPERLIQUID_PUBLIC_KEY")
    timeout: int = 10
    retry_attempts: int = 3
    retry_backoff: float = 0.5


class TradingConfig(BaseSettings):
    """Trading configuration."""
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False)
    
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, alias="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, alias="FLATTEN_ON_BREACH")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")


class Settings(BaseSettings):
    """Application settings."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Sub-configs
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    coinglass: CoinGlassConfig = Field(default_factory=CoinGlassConfig)
    hyperliquid: HyperliquidConfig = Field(default_factory=HyperliquidConfig)
    trading: TradingConfig = Field(default_factory=TradingConfig)
    
    # Direct settings
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")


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
    config_path = Path("config") / f"{config_name}.yaml"
    if not config_path.exists():
        # Try with .yml extension
        config_path = Path("config") / f"{config_name}.yml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_name}.yaml")
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def get_config_path() -> Path:
    """Get configuration directory path."""
    return Path("config")


class ConfigManager:
    """Manages all configuration files."""
    
    def __init__(self, config_dir: Optional[str] = None):
        self.config_dir = Path(config_dir) if config_dir else get_config_path()
        self._cache: Dict[str, Any] = {}
    
    def load(self, config_name: str) -> Dict[str, Any]:
        """Load configuration with caching."""
        if config_name not in self._cache:
            config_path = self.config_dir / f"{config_name}.yaml"
            if not config_path.exists():
                config_path = self.config_dir / f"{config_name}.yml"
            
            with open(config_path, "r") as f:
                self._cache[config_name] = yaml.safe_load(f)
        
        return self._cache[config_name]
    
    def get_assets(self) -> Dict[str, Any]:
        """Get assets configuration."""
        return self.load("assets")
    
    def get_data_sources(self) -> Dict[str, Any]:
        """Get data sources configuration."""
        return self.load("data_sources")
    
    def get_model_registry(self) -> Dict[str, Any]:
        """Get model registry configuration."""
        return self.load("model_registry")
    
    def get_risk_limits(self) -> Dict[str, Any]:
        """Get risk limits configuration."""
        return self.load("risk_limits")
    
    def get_walk_forward(self) -> Dict[str, Any]:
        """Get walk-forward configuration."""
        return self.load("walk_forward")
    
    def get_live_trading(self) -> Dict[str, Any]:
        """Get live trading configuration."""
        return self.load("live_trading")
    
    def clear_cache(self) -> None:
        """Clear configuration cache."""
        self._cache.clear()


# Global config manager
_config_manager: Optional[ConfigManager] = None


def get_config_manager() -> ConfigManager:
    """Get or create global config manager."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager