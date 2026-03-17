import os
from typing import Optional
from pathlib import Path
import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class DatabaseConfig(BaseModel):
    url: str = Field(default=os.getenv("DB_URL", ""), description="Database URL")
    url_fallback: str = Field(default=os.getenv("DB_URL_FALLBACK", "sqlite:///fallback.db"))


class CoinGlassConfig(BaseModel):
    api_key: str = Field(default=os.getenv("COINGLASS_API_KEY", ""))
    base_url: str = Field(default=os.getenv("COINGLASS_BASE_URL", "https://open-api.coinglass.com/public"))
    rate_limit_per_minute: int = 100
    timeout_seconds: int = 30
    retry_attempts: int = 3
    retry_backoff_seconds: float = 1.0


class HyperliquidConfig(BaseModel):
    testnet_url: str = Field(default=os.getenv("HYPERLIQUID_TESTNET_URL", "https://api.hyperliquid-testnet.xyz"))
    mainnet_url: str = Field(default=os.getenv("HYPERLIQUID_MAINNET_URL", "https://api.hyperliquid.xyz"))
    private_key: str = Field(default=os.getenv("HYPERLIQUID_PRIVATE_KEY", ""))
    public_key: str = Field(default=os.getenv("HYPERLIQUID_PUBLIC_KEY", ""))
    use_testnet: bool = Field(default=os.getenv("HYPERLIQUID_USE_TESTNET", "true").lower() == "true")
    timeout_seconds: int = 10
    retry_attempts: int = 3
    retry_backoff_seconds: float = 0.5


class FeatureFlags(BaseModel):
    live_trading_enabled: bool = Field(default=False)
    paper_mode: bool = Field(default=True)
    flatten_on_breach: bool = Field(default=True)
    enable_shadow_mode: bool = Field(default=False)


class AppConfig(BaseSettings):
    db: DatabaseConfig = DatabaseConfig()
    coinglass: CoinGlassConfig = CoinGlassConfig()
    hyperliquid: HyperliquidConfig = HyperliquidConfig()
    flags: FeatureFlags = FeatureFlags()
    log_level: str = Field(default=os.getenv("LOG_LEVEL", "INFO"))
    initial_paper_equity: float = Field(default=100000.0)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


def load_config(config_dir: str = "config") -> dict:
    """Load all YAML configuration files from the config directory."""
    config = {}
    config_path = Path(config_dir)
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config directory {config_dir} not found")
    
    for yaml_file in config_path.glob("*.yaml"):
        with open(yaml_file, "r") as f:
            config[yaml_file.stem] = yaml.safe_load(f)
    
    return config
