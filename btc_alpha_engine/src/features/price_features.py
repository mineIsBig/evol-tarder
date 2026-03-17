# src/features/price_features.py
"""Price-based feature engineering for BTC Alpha Engine."""
from typing import List, Optional
import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class PriceFeatureEngineer:
    """Engineer price-based features."""
    
    def __init__(self):
        self.horizons = [1, 4, 8, 12, 24]
    
    def calculate_returns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate returns for multiple horizons."""
        df = df.copy()
        
        for h in self.horizons:
            df[f'return_{h}h'] = df['close'].pct_change(h)
        
        return df
    
    def calculate_log_returns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate log returns for multiple horizons."""
        df = df.copy()
        
        for h in self.horizons:
            df[f'log_return_{h}h'] = np.log(df['close'] / df['close'].shift(h))
        
        return df
    
    def calculate_realized_volatility(self, df: pd.DataFrame, 
                                     windows: List[int] = None) -> pd.DataFrame:
        """Calculate realized volatility for multiple windows."""
        if windows is None:
            windows = [6, 12, 24, 48, 72]
        
        df = df.copy()
        
        # Calculate hourly returns
        df['hourly_return'] = df['close'].pct_change()
        
        for window in windows:
            df[f'realized_vol_{window}h'] = (
                df['hourly_return'].rolling(window=window).std() * np.sqrt(window)
            )
        
        return df
    
    def calculate_price_momentum(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate price momentum indicators."""
        df = df.copy()
        
        # Simple moving averages
        for window in [12, 24, 48, 72]:
            df[f'sma_{window}h'] = df['close'].rolling(window=window).mean()
            df[f'ema_{window}h'] = df['close'].ewm(span=window, adjust=False).mean()
        
        # Price distance from moving averages
        for window in [12, 24, 48, 72]:
            df[f'price_dist_sma_{window}h'] = (
                (df['close'] - df[f'sma_{window}h']) / df[f'sma_{window}h']
            )
        
        # Rate of change
        for h in self.horizons:
            df[f'roc_{h}h'] = (
                (df['close'] - df['close'].shift(h)) / df['close'].shift(h)
            )
        
        return df
    
    def calculate_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate volatility-based features."""
        df = df.copy()
        
        # True range
        df['tr'] = np.maximum(
            df['high'] - df['low'],
            np.maximum(
                abs(df['high'] - df['close'].shift(1)),
                abs(df['low'] - df['close'].shift(1))
            )
        )
        
        # Average true range
        for window in [12, 24, 48]:
            df[f'atr_{window}h'] = df['tr'].rolling(window=window).mean()
        
        # Bollinger Bands
        for window in [20, 50]:
            sma = df['close'].rolling(window=window).mean()
            std = df['close'].rolling(window=window).std()
            df[f'bb_upper_{window}h'] = sma + 2 * std
            df[f'bb_lower_{window}h'] = sma - 2 * std
            df[f'bb_width_{window}h'] = (df[f'bb_upper_{window}h'] - df[f'bb_lower_{window}h']) / sma
            df[f'bb_position_{window}h'] = (df['close'] - df[f'bb_lower_{window}h']) / (df[f'bb_upper_{window}h'] - df[f'bb_lower_{window}h'])
        
        return df
    
    def calculate_volume_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate volume-based features."""
        df = df.copy()
        
        # Volume moving averages
        for window in [12, 24, 48]:
            df[f'volume_sma_{window}h'] = df['volume'].rolling(window=window).mean()
            df[f'volume_ratio_{window}h'] = df['volume'] / df[f'volume_sma_{window}h']
        
        # Volume-weighted price
        df['vwap'] = (df['close'] * df['volume']).cumsum() / df['volume'].cumsum()
        
        # Price-volume trend
        df['pvt'] = ((df['close'] - df['close'].shift(1)) / df['close'].shift(1) * df['volume']).cumsum()
        
        # On-balance volume
        df['obv'] = np.where(
            df['close'] > df['close'].shift(1),
            df['volume'],
            np.where(
                df['close'] < df['close'].shift(1),
                -df['volume'],
                0
            )
        ).cumsum()
        
        return df
    
    def calculate_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all price features."""
        df = df.copy()
        
        df = self.calculate_returns(df)
        df = self.calculate_log_returns(df)
        df = self.calculate_realized_volatility(df)
        df = self.calculate_price_momentum(df)
        df = self.calculate_volatility_features(df)
        df = self.calculate_volume_features(df)
        
        return df