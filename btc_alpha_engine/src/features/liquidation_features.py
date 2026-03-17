# src/features/liquidation_features.py
"""Liquidation feature engineering for BTC Alpha Engine."""
from typing import List, Optional
import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class LiquidationFeatureEngineer:
    """Engineer liquidation-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48]
    
    def calculate_liquidation_imbalance(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation imbalance features."""
        df = df.copy()
        
        # Total liquidations
        df['total_liquidation_usd'] = df['total_liquidation_usd'].fillna(0)
        df['long_liquidation_usd'] = df['long_liquidation_usd'].fillna(0)
        df['short_liquidation_usd'] = df['short_liquidation_usd'].fillna(0)
        
        # Imbalance ratio
        total_liq = df['long_liquidation_usd'] + df['short_liquidation_usd']
        df['liquidation_imbalance'] = np.where(
            total_liq > 0,
            (df['long_liquidation_usd'] - df['short_liquidation_usd']) / total_liq,
            0
        )
        
        # Long/short liquidation ratio
        df['long_short_liq_ratio'] = np.where(
            df['short_liquidation_usd'] > 0,
            df['long_liquidation_usd'] / df['short_liquidation_usd'],
            np.where(df['long_liquidation_usd'] > 0, np.inf, 1)
        )
        
        return df
    
    def calculate_liquidation_shock(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation shock features."""
        df = df.copy()
        
        # Liquidation spikes (sudden large liquidations)
        for window in self.windows:
            rolling_mean = df['total_liquidation_usd'].rolling(window=window).mean()
            rolling_std = df['total_liquidation_usd'].rolling(window=window).std()
            
            # Z-score of liquidations
            df[f'liq_zscore_{window}h'] = np.where(
                rolling_std > 0,
                (df['total_liquidation_usd'] - rolling_mean) / rolling_std,
                0
            )
            
            # Shock flag (z-score > 3)
            df[f'liq_shock_{window}h'] = (df[f'liq_zscore_{window}h'] > 3).astype(int)
        
        return df
    
    def calculate_liquidation_cascade(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation cascade features."""
        df = df.copy()
        
        # Cascade detection: consecutive periods of high liquidations
        for window in [3, 6, 12]:
            # High liquidation threshold (95th percentile)
            threshold = df['total_liquidation_usd'].rolling(window=24).quantile(0.95)
            
            # Count consecutive high liquidation periods
            high_liq = df['total_liquidation_usd'] > threshold
            df[f'liq_cascade_{window}h'] = (
                high_liq.rolling(window=window).sum() >= window
            ).astype(int)
        
        # Cumulative liquidations over recent periods
        for window in [6, 12, 24]:
            df[f'liq_cumulative_{window}h'] = df['total_liquidation_usd'].rolling(window=window).sum()
        
        return df
    
    def calculate_liquidation_regime(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation regime features."""
        df = df.copy()
        
        # Liquidation regime classification
        for window in [24, 48]:
            median_liq = df['total_liquidation_usd'].rolling(window=window).median()
            p75_liq = df['total_liquidation_usd'].rolling(window=window).quantile(0.75)
            p90_liq = df['total_liquidation_usd'].rolling(window=window).quantile(0.90)
            
            # Regime classification
            conditions = [
                df['total_liquidation_usd'] > p90_liq,
                df['total_liquidation_usd'] > p75_liq,
                df['total_liquidation_usd'] > median_liq
            ]
            choices = [3, 2, 1]  # High, elevated, normal
            df[f'liq_regime_{window}h'] = np.select(conditions, choices, default=0)
        
        return df
    
    def calculate_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all liquidation features."""
        df = df.copy()
        
        df = self.calculate_liquidation_imbalance(df)
        df = self.calculate_liquidation_shock(df)
        df = self.calculate_liquidation_cascade(df)
        df = self.calculate_liquidation_regime(df)
        
        return df