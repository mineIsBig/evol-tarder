"""Funding rate feature engineering for BTC Alpha Engine."""
from typing import List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class FundingFeatureEngineer:
    """Engineer funding rate-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48, 72]  # hours
    
    def compute_funding_level(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Compute funding level features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with level features added
        """
        df = df.copy()
        
        # Current funding rate
        df["funding_current"] = df[funding_col]
        
        # Funding sign
        df["funding_sign"] = np.sign(df[funding_col])
        
        # Funding magnitude
        df["funding_abs"] = df[funding_col].abs()
        
        # Funding percentiles
        for window in self.windows:
            df[f"funding_pctile_{window}h"] = df[funding_col].rolling(window=window).apply(
                lambda x: pd.Series(x).rank(pct=True).iloc[-1]
            )
        
        return df
    
    def compute_funding_changes(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Compute funding change features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with change features added
        """
        df = df.copy()
        
        # First differences
        for lag in [1, 4, 8, 24]:
            df[f"funding_diff_{lag}h"] = df[funding_col].diff(lag)
        
        # Percentage changes
        for lag in [1, 4, 8, 24]:
            df[f"funding_pct_change_{lag}h"] = df[funding_col].pct_change(lag)
        
        # Rate of change (velocity)
        df["funding_velocity"] = df[funding_col].diff()
        
        # Acceleration
        df["funding_acceleration"] = df["funding_velocity"].diff()
        
        return df
    
    def compute_funding_zscore(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Compute funding z-score features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with z-score features added
        """
        df = df.copy()
        
        for window in self.windows:
            rolling_mean = df[funding_col].rolling(window=window).mean()
            rolling_std = df[funding_col].rolling(window=window).std()
            
            df[f"funding_zscore_{window}h"] = (df[funding_col] - rolling_mean) / rolling_std
        
        return df
    
    def compute_funding_persistence(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Compute funding persistence features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with persistence features added
        """
        df = df.copy()
        
        # Consecutive periods with same sign
        df["funding_sign"] = np.sign(df[funding_col])
        
        # Count consecutive positive/negative periods
        df["funding_consecutive_pos"] = (
            df["funding_sign"].groupby((df["funding_sign"] != df["funding_sign"].shift()).cumsum()).cumcount() + 1
        ) * (df["funding_sign"] > 0)
        
        df["funding_consecutive_neg"] = (
            df["funding_sign"].groupby((df["funding_sign"] != df["funding_sign"].shift()).cumsum()).cumcount() + 1
        ) * (df["funding_sign"] < 0)
        
        # Moving averages
        for window in self.windows:
            df[f"funding_ma_{window}h"] = df[funding_col].rolling(window=window).mean()
        
        return df
    
    def compute_funding_extremes(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Compute funding extreme flag features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with extreme features added
        """
        df = df.copy()
        
        # Extreme funding flags (beyond 2 std)
        for window in [24, 48, 72]:
            rolling_mean = df[funding_col].rolling(window=window).mean()
            rolling_std = df[funding_col].rolling(window=window).std()
            
            df[f"funding_extreme_high_{window}h"] = (
                df[funding_col] > rolling_mean + 2 * rolling_std
            ).astype(int)
            
            df[f"funding_extreme_low_{window}h"] = (
                df[funding_col] < rolling_mean - 2 * rolling_std
            ).astype(int)
        
        # Funding spike detection
        df["funding_spike"] = (df[funding_col].abs() > 0.001).astype(int)
        
        return df
    
    def compute_all_features(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Compute all funding-based features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with all features added
        """
        df = df.copy()
        
        df = self.compute_funding_level(df, funding_col)
        df = self.compute_funding_changes(df, funding_col)
        df = self.compute_funding_zscore(df, funding_col)
        df = self.compute_funding_persistence(df, funding_col)
        df = self.compute_funding_extremes(df, funding_col)
        
        logger.info(f"Computed funding features: {len(df.columns)} total columns")
        
        return df


def compute_funding_features(df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
    """Convenience function to compute all funding features.
    
    Args:
        df: DataFrame with funding data
        funding_col: Column name for funding rate
        
    Returns:
        DataFrame with all funding features
    """
    engineer = FundingFeatureEngineer()
    return engineer.compute_all_features(df, funding_col)
