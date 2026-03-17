# src/features/oi_features.py
"""Open interest feature engineering for BTC Alpha Engine."""
from typing import List, Optional
import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class OIFeatureEngineer:
    """Engineer open interest-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48, 72]
    
    def calculate_oi_level(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate OI level features."""
        df = df.copy()
        
        # Current OI
        df['oi'] = df['open_interest'].fillna(0)
        
        # OI moving averages
        for window in self.windows:
            df[f'oi_sma_{window}h'] = df['oi'].rolling(window=window).mean()
            df[f'oi_ema_{window}h'] = df['oi'].ewm(span=window, adjust=False).mean()
        
        # OI percentiles
        for window in self.windows:
            df[f'oi_pct_rank_{window}h'] = (
                df['oi'].rolling(window=window).apply(
                    lambda x: pd.Series(x).rank(pct=True).iloc[-1]
                )
            )
        
        return df
    
    def calculate_oi_change(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate OI change features."""
        df = df.copy()
        
        # OI changes
        for period in [1, 4, 8, 12, 24]:
            df[f'oi_change_{period}h'] = df['oi'].diff(period)
            df[f'oi_change_pct_{period}h'] = df['oi'].pct_change(period)
        
        # OI velocity (rate of change)
        for window in [6, 12, 24]:
            df[f'oi_velocity_{window}h'] = (
                df['oi'].diff().rolling(window=window).mean()
            )
        
        return df
    
    def calculate_oi_acceleration(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate OI acceleration features."""
        df = df.copy()
        
        # OI acceleration (second derivative)
        oi_diff = df['oi'].diff()
        for window in [6, 12, 24]:
            df[f'oi_acceleration_{window}h'] = oi_diff.diff().rolling(window=window).mean()
        
        return df
    
    def calculate_oi_divergence(self, df: pd.DataFrame, price_df: pd.DataFrame) -> pd.DataFrame:
        """Calculate OI-price divergence features."""
        df = df.copy()
        
        # Merge with price data
        if price_df is not None and not price_df.empty:
            df = df.join(price_df[['close']], how='left')
            
            # Price change
            df['price_change_24h'] = df['close'].pct_change(24)
            
            # OI change
            df['oi_change_24h'] = df['oi'].pct_change(24)
            
            # Divergence: OI up, price down (potential short buildup)
            df['oi_price_divergence_bearish'] = (
                (df['oi_change_24h'] > 0.05) & (df['price_change_24h'] < -0.02)
            ).astype(int)
            
            # Divergence: OI down, price up (potential short squeeze)
            df['oi_price_divergence_bullish'] = (
                (df['oi_change_24h'] < -0.05) & (df['price_change_24h'] > 0.02)
            ).astype(int)
            
            # Correlation between OI and price
            for window in [24, 48, 72]:
                df[f'oi_price_corr_{window}h'] = (
                    df['oi'].rolling(window=window).corr(df['close'])
                )
        
        return df
    
    def calculate_all_features(self, df: pd.DataFrame, price_df: pd.DataFrame = None) -> pd.DataFrame:
        """Calculate all OI features."""
        df = df.copy()
        
        df = self.calculate_oi_level(df)
        df = self.calculate_oi_change(df)
        df = self.calculate_oi_acceleration(df)
        
        if price_df is not None:
            df = self.calculate_oi_divergence(df, price_df)
        
        return df