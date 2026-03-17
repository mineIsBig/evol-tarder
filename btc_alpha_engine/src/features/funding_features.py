# src/features/funding_features.py
"""Funding rate feature engineering for BTC Alpha Engine."""
from typing import List, Optional
import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class FundingFeatureEngineer:
    """Engineer funding rate-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48, 72]
    
    def calculate_funding_level(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate funding rate level features."""
        df = df.copy()
        
        # Current funding rate
        df['funding_rate'] = df['funding_rate'].fillna(0)
        
        # Funding rate sign (positive = longs pay shorts)
        df['funding_sign'] = np.sign(df['funding_rate'])
        
        # Funding rate magnitude
        df['funding_abs'] = df['funding_rate'].abs()
        
        # Funding rate percentiles
        for window in self.windows:
            df[f'funding_pct_rank_{window}h'] = (
                df['funding_rate'].rolling(window=window).apply(
                    lambda x: pd.Series(x).rank(pct=True).iloc[-1]
                )
            )
        
        return df
    
    def calculate_funding_change(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate funding rate change features."""
        df = df.copy()
        
        # Funding rate changes
        for period in [1, 4, 8, 12, 24]:
            df[f'funding_change_{period}h'] = df['funding_rate'].diff(period)
        
        # Funding rate momentum (rate of change of change)
        for window in [6, 12, 24]:
            df[f'funding_momentum_{window}h'] = (
                df['funding_rate'].diff().rolling(window=window).mean()
            )
        
        return df
    
    def calculate_funding_zscore(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate funding rate z-scores."""
        df = df.copy()
        
        for window in self.windows:
            rolling_mean = df['funding_rate'].rolling(window=window).mean()
            rolling_std = df['funding_rate'].rolling(window=window).std()
            df[f'funding_zscore_{window}h'] = (
                (df['funding_rate'] - rolling_mean) / rolling_std.replace(0, np.nan)
            )
        
        return df
    
    def calculate_funding_persistence(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate funding rate persistence features."""
        df = df.copy()
        
        # Consecutive periods with same sign
        df['funding_sign_change'] = (df['funding_sign'] != df['funding_sign'].shift(1)).astype(int)
        df['funding_streak'] = df['funding_sign_change'].cumsum()
        
        # Count consecutive same-sign periods
        df['funding_consecutive_positive'] = (
            df['funding_sign'].eq(1).astype(int).groupby(
                (df['funding_sign'].ne(1)).cumsum()
            ).cumsum()
        )
        
        df['funding_consecutive_negative'] = (
            df['funding_sign'].eq(-1).astype(int).groupby(
                (df['funding_sign'].ne(-1)).cumsum()
            ).cumsum()
        )
        
        return df
    
    def calculate_funding_extreme_flags(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate funding rate extreme flags."""
        df = df.copy()
        
        # Extreme funding rate flags
        df['funding_extreme_high'] = (df['funding_rate'] > df['funding_rate'].quantile(0.95)).astype(int)
        df['funding_extreme_low'] = (df['funding_rate'] < df['funding_rate'].quantile(0.05)).astype(int)
        
        # Funding rate spikes (sudden large changes)
        funding_change = df['funding_rate'].diff().abs()
        for window in [12, 24]:
            threshold = funding_change.rolling(window=window).quantile(0.95)
            df[f'funding_spike_{window}h'] = (funding_change > threshold).astype(int)
        
        return df
    
    def calculate_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all funding features."""
        df = df.copy()
        
        df = self.calculate_funding_level(df)
        df = self.calculate_funding_change(df)
        df = self.calculate_funding_zscore(df)
        df = self.calculate_funding_persistence(df)
        df = self.calculate_funding_extreme_flags(df)
        
        return df