"""Configuration management for BTC Alpha Engine."""
import os
from pathlib import Path
from typing import Any, Dict, Optional, List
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
    db_url: str = Field(default="sqlite:///btc_alpha.db", alias="DB_URL")
    db_url_fallback: str = Field(default="sqlite:///btc_alpha_fallback.db", alias="DB_URL_FALLBACK")
    
    # CoinGlass API
    coinglass_api_key: Optional[str] = Field(default=None, alias="COINGLASS_API_KEY")
    
    # Hyperliquid Trading (live trading keys - disabled by default)
    hyperliquid_private_key: Optional[str] = Field(default=None, alias="HYPERLIQUID_PRIVATE_KEY")
    hyperliquid_public_key: Optional[str] = Field(default=None, alias="HYPERLIQUID_PUBLIC_KEY")
    hyperliquid_vault_address: Optional[str] = Field(default=None, alias="HYPERLIQUID_VAULT_ADDRESS")
    hyperliquid_testnet: bool = Field(default=True, alias="HYPERLIQUID_TESTNET")
    hyperliquid_mainnet_url: str = Field(default="https://api.hyperliquid.xyz", alias="HYPERLIQUID_MAINNET_URL")
    hyperliquid_testnet_url: str = Field(default="https://api.hyperliquid-testnet.xyz", alias="HYPERLIQUID_TESTNET_URL")
    
    # Feature Flags - SAFETY FIRST, all disabled by default
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, alias="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, alias="FLATTEN_ON_BREACH")
    shadow_mode: bool = Field(default=False, alias="SHADOW_MODE")
    
    # Risk Configuration
    daily_loss_limit: float = Field(default=0.05, alias="DAILY_LOSS_LIMIT")
    eod_trailing_loss_limit: float = Field(default=0.05, alias="EOD_TRAILING_LOSS_LIMIT")
    max_position_size: float = Field(default=0.10, alias="MAX_POSITION_SIZE")
    max_leverage: float = Field(default=5.0, alias="MAX_LEVERAGE")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")
    
    # Model Training
    enable_torch_models: bool = Field(default=False, alias="ENABLE_TORCH_MODELS")
    walk_forward_folds: int = Field(default=5, alias="WALK_FORWARD_FOLDS")
    min_train_samples: int = Field(default=500, alias="MIN_TRAIN_SAMPLES")
    
    # Paths
    model_storage_path: str = Field(default="./models", alias="MODEL_STORAGE_PATH")
    data_cache_path: str = Field(default="./cache", alias="DATA_CACHE_PATH")
    log_path: str = Field(default="./logs", alias="LOG_PATH")
    
    @validator("daily_loss_limit", "eod_trailing_loss_limit")
    def validate_risk_limits(cls, v: float) -> float:
        if not 0 < v < 1:
            raise ValueError("Risk limits must be between 0 and 1 (0.05 = 5%)")
        return v
    
    @validator("max_position_size")
    def validate_position_size(cls, v: float) -> float:
        if not 0 < v <= 1:
            raise ValueError("Max position size must be between 0 and 1")
        return v
    
    @property
    def has_live_trading_keys(self) -> bool:
        """Check if live trading API keys are configured."""
        return bool(self.hyperliquid_private_key and self.hyperliquid_public_key)
    
    @property
    def can_enable_live_trading(self) -> bool:
        """Check if live trading can be safely enabled."""
        # Require explicit flag AND API keys
        return self.live_trading_enabled and self.has_live_trading_keys and not self.paper_mode
    
    @property
    def hyperliquid_base_url(self) -> str:
        """Get the appropriate Hyperliquid base URL."""
        if self.hyperliquid_testnet:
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


def reload_settings() -> Settings:
    """Reload settings from environment (useful for testing)."""
    global _settings
    _settings = Settings()
    return _settings


def load_yaml_config(config_name: str) -> Dict[str, Any]:
    """Load a YAML configuration file from the config directory."""
    config_dir = Path(__file__).parent.parent.parent / "config"
    config_path = config_dir / f"{config_name}.yaml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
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
    """Load walk-forward validation configuration."""
    return load_yaml_config("walk_forward")


def load_live_trading_config() -> Dict[str, Any]:
    """Load live trading configuration."""
    return load_yaml_config("live_trading")


def load_assets_config() -> Dict[str, Any]:
    """Load assets configuration."""
    return load_yaml_config("assets")


def get_all_horizons() -> List[int]:
    """Get all prediction horizons in hours."""
    return [1, 4, 8, 12, 24]


def get_model_storage_path() -> Path:
    """Get the model storage path, creating if necessary."""
    settings = get_settings()
    path = Path(settings.model_storage_path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_data_cache_path() -> Path:
    """Get the data cache path, creating if necessary."""
    settings = get_settings()
    path = Path(settings.data_cache_path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_log_path() -> Path:
    """Get the log path, creating if necessary."""
    settings = get_settings()
    path = Path(settings.log_path)
    path.mkdir(parents=True, exist_ok=True)
    return path
