import pandas as pd
import numpy as np
from typing import List, Dict, Any
from src.common.logging import get_logger

logger = get_logger(__name__)


class PriceFeatureEngineer:
    """Engineer price-based features."""
    
    @staticmethod
    def calculate_returns(df: pd.DataFrame, horizons: List[int] = [1, 4, 8, 12, 24]) -> pd.DataFrame:
        """Calculate returns for multiple horizons."""
        for h in horizons:
            df[f"return_{h}h"] = df["close"].pct_change(h)
        return df
    
    @staticmethod
    def calculate_realized_volatility(df: pd.DataFrame, windows: List[int] = [12, 24, 48]) -> pd.DataFrame:
        """Calculate realized volatility for multiple windows."""
        for w in windows:
            df[f"realized_vol_{w}h"] = df["close"].pct_change().rolling(w).std() * np.sqrt(w)
        return df
    
    @staticmethod
    def calculate_moving_averages(df: pd.DataFrame, windows: List[int] = [12, 24, 48, 96]) -> pd.DataFrame:
        """Calculate moving averages."""
        for w in windows:
            df[f"ma_{w}h"] = df["close"].rolling(w).mean()
            df[f"ma_ratio_{w}h"] = df["close"] / df[f"ma_{w}h"]
        return df
    
    @staticmethod
    def calculate_price_momentum(df: pd.DataFrame, windows: List[int] = [12, 24, 48]) -> pd.DataFrame:
        """Calculate price momentum features."""
        for w in windows:
            df[f"momentum_{w}h"] = df["close"] / df["close"].shift(w) - 1
        return df
    
    @staticmethod
    def calculate_atr(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
        """Calculate Average True Range."""
        high_low = df["high"] - df["low"]
        high_close = np.abs(df["high"] - df["close"].shift())
        low_close = np.abs(df["low"] - df["close"].shift())
        
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df[f"atr_{window}h"] = tr.rolling(window).mean()
        df["atr_ratio"] = df[f"atr_{window}h"] / df["close"]
        
        return df
    
    @staticmethod
    def calculate_volume_features(df: pd.DataFrame, windows: List[int] = [12, 24]) -> pd.DataFrame:
        """Calculate volume-based features."""
        for w in windows:
            df[f"volume_ma_{w}h"] = df["volume"].rolling(w).mean()
            df[f"volume_ratio_{w}h"] = df["volume"] / df[f"volume_ma_{w}h"]
        
        df["volume_price_trend"] = df["volume"] * df["close"].pct_change()
        return df
    
    @staticmethod
    def calculate_all_features(df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all price features."""
        df = df.copy()
        df = PriceFeatureEngineer.calculate_returns(df)
        df = PriceFeatureEngineer.calculate_realized_volatility(df)
        df = PriceFeatureEngineer.calculate_moving_averages(df)
        df = PriceFeatureEngineer.calculate_price_momentum(df)
        df = PriceFeatureEngineer.calculate_atr(df)
        df = PriceFeatureEngineer.calculate_volume_features(df)
        return df
