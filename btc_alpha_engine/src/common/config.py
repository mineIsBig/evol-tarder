import os
from pathlib import Path
from typing import Any, Dict, Optional
import yaml
from pydantic import BaseSettings, Field
from dotenv import load_dotenv


load_dotenv()


class DatabaseSettings(BaseSettings):
    url: str = Field(default="sqlite:///btc_alpha.db", env="DB_URL")
    url_fallback: str = Field(default="sqlite:///btc_alpha.db", env="DB_URL_FALLBACK")


class CoinGlassSettings(BaseSettings):
    api_key: str = Field(default="", env="COINGLASS_API_KEY")
    base_url: str = "https://open-api.coinglass.com/public"
    rate_limit: int = 100
    timeout: int = 30
    retry_attempts: int = 3
    retry_backoff: float = 1.0


class HyperliquidSettings(BaseSettings):
    testnet_url: str = Field(default="https://api.hyperliquid-testnet.xyz", env="HYPERLIQUID_TESTNET_URL")
    mainnet_url: str = Field(default="https://api.hyperliquid.xyz", env="HYPERLIQUID_MAINNET_URL")
    private_key: str = Field(default="", env="HYPERLIQUID_PRIVATE_KEY")
    public_key: str = Field(default="", env="HYPERLIQUID_PUBLIC_KEY")
    timeout: int = 10
    retry_attempts: int = 3
    retry_backoff: float = 0.5


class TradingSettings(BaseSettings):
    live_trading_enabled: bool = Field(default=False, env="LIVE_TRADING_ENABLED")
    paper_mode: bool = Field(default=True, env="PAPER_MODE")
    flatten_on_breach: bool = Field(default=True, env="FLATTEN_ON_BREACH")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")


class Settings:
    def __init__(self):
        self.database = DatabaseSettings()
        self.coinglass = CoinGlassSettings()
        self.hyperliquid = HyperliquidSettings()
        self.trading = TradingSettings()
        self._config_cache: Dict[str, Any] = {}
    
    def load_yaml_config(self, filename: str) -> Dict[str, Any]:
        if filename in self._config_cache:
            return self._config_cache[filename]
        
        config_path = Path(__file__).parent.parent.parent / "config" / filename
        if config_path.exists():
            with open(config_path, "r") as f:
                self._config_cache[filename] = yaml.safe_load(f)
                return self._config_cache[filename]
        return {}
    
    @property
    def assets(self) -> Dict[str, Any]:
        return self.load_yaml_config("assets.yaml")
    
    @property
    def data_sources(self) -> Dict[str, Any]:
        return self.load_yaml_config("data_sources.yaml")
    
    @property
    def model_registry(self) -> Dict[str, Any]:
        return self.load_yaml_config("model_registry.yaml")
    
    @property
    def risk_limits(self) -> Dict[str, Any]:
        return self.load_yaml_config("risk_limits.yaml")
    
    @property
    def walk_forward(self) -> Dict[str, Any]:
        return self.load_yaml_config("walk_forward.yaml")
    
    @property
    def live_trading(self) -> Dict[str, Any]:
        return self.load_yaml_config("live_trading.yaml")


_settings: Optional[Settings] = None


def load_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
