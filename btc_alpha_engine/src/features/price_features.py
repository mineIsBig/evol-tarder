"""Price-based feature engineering for BTC Alpha Engine."""
from typing import List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class PriceFeatureEngineer:
    """Engineer price-based features."""
    
    def __init__(self):
        self.horizons = [1, 4, 8, 12, 24]  # hours
    
    def calculate_returns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate returns at multiple horizons.
        
        Args:
            df: DataFrame with price data
            
        Returns:
            DataFrame with return features
        """
        df = df.copy()
        
        for h in self.horizons:
            df[f"return_{h}h"] = df["close"].pct_change(h)
        
        logger.info("Calculated returns", horizons=self.horizons)
        return df
    
    def calculate_volatility(self, df: pd.DataFrame, windows: List[int] = None) -> pd.DataFrame:
        """Calculate realized volatility at multiple windows.
        
        Args:
            df: DataFrame with price data
            windows: List of window sizes in hours
            
        Returns:
            DataFrame with volatility features
        """
        df = df.copy()
        
        if windows is None:
            windows = [6, 12, 24, 48, 72]
        
        # Calculate hourly returns first
        df["hourly_return"] = df["close"].pct_change()
        
        for window in windows:
            df[f"volatility_{window}h"] = df["hourly_return"].rolling(window).std() * np.sqrt(window)
        
        logger.info("Calculated volatility", windows=windows)
        return df
    
    def calculate_momentum(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate momentum indicators.
        
        Args:
            df: DataFrame with price data
            
        Returns:
            DataFrame with momentum features
        """
        df = df.copy()
        
        # Simple moving averages
        for window in [12, 24, 48]:
            df[f"sma_{window}h"] = df["close"].rolling(window).mean()
            df[f"sma_ratio_{window}h"] = df["close"] / df[f"sma_{window}h"]
        
        # Exponential moving averages
        for span in [12, 24, 48]:
            df[f"ema_{span}h"] = df["close"].ewm(span=span).mean()
            df[f"ema_ratio_{span}h"] = df["close"] / df[f"ema_{span}h"]
        
        # Rate of change
        for h in [1, 4, 8, 24]:
            df[f"roc_{h}h"] = df["close"].pct_change(h)
        
        logger.info("Calculated momentum features")
        return df
    
    def calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate technical indicators.
        
        Args:
            df: DataFrame with OHLC data
            
        Returns:
            DataFrame with technical features
        """
        df = df.copy()
        
        # RSI
        delta = df["close"].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df["rsi_14"] = 100 - (100 / (1 + rs))
        
        # Bollinger Bands
        df["bb_middle"] = df["close"].rolling(window=20).mean()
        bb_std = df["close"].rolling(window=20).std()
        df["bb_upper"] = df["bb_middle"] + (bb_std * 2)
        df["bb_lower"] = df["bb_middle"] - (bb_std * 2)
        df["bb_position"] = (df["close"] - df["bb_lower"]) / (df["bb_upper"] - df["bb_lower"])
        
        # ATR (Average True Range)
        high_low = df["high"] - df["low"]
        high_close = np.abs(df["high"] - df["close"].shift())
        low_close = np.abs(df["low"] - df["close"].shift())
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df["atr_14"] = tr.rolling(window=14).mean()
        df["atr_ratio"] = df["atr_14"] / df["close"]
        
        logger.info("Calculated technical indicators")
        return df
    
    def calculate_volume_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate volume-based features.
        
        Args:
            df: DataFrame with price and volume data
            
        Returns:
            DataFrame with volume features
        """
        df = df.copy()
        
        # Volume moving averages
        for window in [12, 24, 48]:
            df[f"volume_sma_{window}h"] = df["volume"].rolling(window).mean()
            df[f"volume_ratio_{window}h"] = df["volume"] / df[f"volume_sma_{window}h"]
        
        # Volume trend
        df["volume_trend"] = df["volume"].pct_change(24)
        
        # On-balance volume
        df["obv"] = (np.sign(df["close"].diff()) * df["volume"]).cumsum()
        df["obv_ratio"] = df["obv"] / df["obv"].rolling(24).mean()
        
        logger.info("Calculated volume features")
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all price-based features.
        
        Args:
            df: DataFrame with price data
            
        Returns:
            DataFrame with all price features
        """
        df = df.copy()
        
        df = self.calculate_returns(df)
        df = self.calculate_volatility(df)
        df = self.calculate_momentum(df)
        df = self.calculate_technical_indicators(df)
        df = self.calculate_volume_features(df)
        
        logger.info("Engineered all price features", columns=len(df.columns))
        return df