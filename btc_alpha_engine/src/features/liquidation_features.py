"""Liquidation feature engineering for BTC Alpha Engine."""
from typing import List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class LiquidationFeatureEngineer:
    """Engineer liquidation-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48]  # hours
    
    def compute_liquidation_imbalance(
        self,
        df: pd.DataFrame,
        long_col: str = "long_liquidation_usd",
        short_col: str = "short_liquidation_usd"
    ) -> pd.DataFrame:
        """Compute liquidation imbalance features.
        
        Args:
            df: DataFrame with liquidation data
            long_col: Column name for long liquidations
            short_col: Column name for short liquidations
            
        Returns:
            DataFrame with imbalance features added
        """
        df = df.copy()
        
        # Total liquidations
        df["liq_total"] = df[long_col] + df[short_col]
        
        # Imbalance ratio
        df["liq_imbalance_ratio"] = (df[long_col] - df[short_col]) / (df["liq_total"] + 1e-10)
        
        # Long dominance
        df["liq_long_dominance"] = df[long_col] / (df["liq_total"] + 1e-10)
        
        # Short dominance
        df["liq_short_dominance"] = df[short_col] / (df["liq_total"] + 1e-10)
        
        # Net liquidation (long - short)
        df["liq_net"] = df[long_col] - df[short_col]
        
        return df
    
    def compute_liquidation_shock(
        self,
        df: pd.DataFrame,
        long_col: str = "long_liquidation_usd",
        short_col: str = "short_liquidation_usd"
    ) -> pd.DataFrame:
        """Compute liquidation shock detection features.
        
        Args:
            df: DataFrame with liquidation data
            long_col: Column name for long liquidations
            short_col: Column name for short liquidations
            
        Returns:
            DataFrame with shock features added
        """
        df = df.copy()
        
        total_col = "liq_total"
        if total_col not in df.columns:
            df[total_col] = df[long_col] + df[short_col]
        
        # Z-score of liquidations
        for window in self.windows:
            rolling_mean = df[total_col].rolling(window=window).mean()
            rolling_std = df[total_col].rolling(window=window).std()
            
            df[f"liq_zscore_{window}h"] = (df[total_col] - rolling_mean) / (rolling_std + 1e-10)
        
        # Shock flags (liquidations > 2 std)
        for window in self.windows:
            rolling_mean = df[total_col].rolling(window=window).mean()
            rolling_std = df[total_col].rolling(window=window).std()
            
            df[f"liq_shock_{window}h"] = (
                df[total_col] > rolling_mean + 2 * rolling_std
            ).astype(int)
        
        # Extreme liquidation events
        df["liq_extreme"] = (df[total_col] > df[total_col].quantile(0.95)).astype(int)
        
        return df
    
    def compute_liquidation_cascade(
        self,
        df: pd.DataFrame,
        long_col: str = "long_liquidation_usd",
        short_col: str = "short_liquidation_usd"
    ) -> pd.DataFrame:
        """Compute liquidation cascade detection features.
        
        Args:
            df: DataFrame with liquidation data
            long_col: Column name for long liquidations
            short_col: Column name for short liquidations
            
        Returns:
            DataFrame with cascade features added
        """
        df = df.copy()
        
        total_col = "liq_total"
        if total_col not in df.columns:
            df[total_col] = df[long_col] + df[short_col]
        
        # Consecutive high liquidation periods
        high_threshold = df[total_col].quantile(0.8)
        df["liq_high"] = (df[total_col] > high_threshold).astype(int)
        
        # Cascade detection (consecutive high liquidation periods)
        df["liq_cascade_count"] = (
            df["liq_high"].groupby((df["liq_high"] != df["liq_high"].shift()).cumsum()).cumcount() + 1
        ) * df["liq_high"]
        
        # Accumulated liquidations over windows
        for window in [6, 12, 24]:
            df[f"liq_cum_{window}h"] = df[total_col].rolling(window=window).sum()
        
        # Liquidation intensity (liquidations per hour)
        for window in [6, 12, 24]:
            df[f"liq_intensity_{window}h"] = df[total_col].rolling(window=window).mean()
        
        return df
    
    def compute_all_features(
        self,
        df: pd.DataFrame,
        long_col: str = "long_liquidation_usd",
        short_col: str = "short_liquidation_usd"
    ) -> pd.DataFrame:
        """Compute all liquidation-based features.
        
        Args:
            df: DataFrame with liquidation data
            long_col: Column name for long liquidations
            short_col: Column name for short liquidations
            
        Returns:
            DataFrame with all features added
        """
        df = df.copy()
        
        df = self.compute_liquidation_imbalance(df, long_col, short_col)
        df = self.compute_liquidation_shock(df, long_col, short_col)
        df = self.compute_liquidation_cascade(df, long_col, short_col)
        
        logger.info(f"Computed liquidation features: {len(df.columns)} total columns")
        
        return df


def compute_liquidation_features(
    df: pd.DataFrame,
    long_col: str = "long_liquidation_usd",
    short_col: str = "short_liquidation_usd"
) -> pd.DataFrame:
    """Convenience function to compute all liquidation features.
    
    Args:
        df: DataFrame with liquidation data
        long_col: Column name for long liquidations
        short_col: Column name for short liquidations
        
    Returns:
        DataFrame with all liquidation features
    """
    engineer = LiquidationFeatureEngineer()
    return engineer.compute_all_features(df, long_col, short_col)
