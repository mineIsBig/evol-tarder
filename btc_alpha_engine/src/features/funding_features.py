"""Funding rate feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class FundingFeatureEngineer:
    """Engineer funding rate-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48, 72]
    
    def calculate_funding_level(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Calculate funding level features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with funding level features
        """
        df = df.copy()
        
        # Raw funding rate
        df["funding_rate_raw"] = df[funding_col]
        
        # Funding rate sign
        df["funding_rate_sign"] = np.sign(df[funding_col])
        
        # Funding rate magnitude
        df["funding_rate_abs"] = df[funding_col].abs()
        
        # Funding rate percentiles
        for window in self.windows:
            df[f"funding_rate_pctile_{window}h"] = df[funding_col].rolling(window=window).apply(
                lambda x: pd.Series(x).rank(pct=True).iloc[-1]
            )
        
        return df
    
    def calculate_funding_change(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Calculate funding change features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with funding change features
        """
        df = df.copy()
        
        # First differences
        for lag in [1, 4, 8, 12, 24]:
            df[f"funding_change_{lag}h"] = df[funding_col].diff(lag)
        
        # Percentage changes
        for lag in [1, 4, 8, 12, 24]:
            df[f"funding_pct_change_{lag}h"] = df[funding_col].pct_change(lag)
        
        return df
    
    def calculate_funding_zscore(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Calculate funding z-score features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with funding z-score features
        """
        df = df.copy()
        
        for window in self.windows:
            mean = df[funding_col].rolling(window=window).mean()
            std = df[funding_col].rolling(window=window).std()
            df[f"funding_zscore_{window}h"] = (df[funding_col] - mean) / std
        
        return df
    
    def calculate_funding_persistence(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Calculate funding persistence features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with funding persistence features
        """
        df = df.copy()
        
        # Consecutive periods of positive/negative funding
        df["funding_positive"] = (df[funding_col] > 0).astype(int)
        df["funding_negative"] = (df[funding_col] < 0).astype(int)
        
        # Streak calculation
        for window in [6, 12, 24]:
            df[f"funding_positive_streak_{window}h"] = df["funding_positive"].rolling(window=window).sum()
            df[f"funding_negative_streak_{window}h"] = df["funding_negative"].rolling(window=window).sum()
        
        # Autocorrelation
        for lag in [1, 4, 8]:
            df[f"funding_autocorr_{lag}h"] = df[funding_col].rolling(window=48).apply(
                lambda x: x.autocorr(lag=lag) if len(x) > lag else np.nan
            )
        
        return df
    
    def calculate_funding_extreme_flags(self, df: pd.DataFrame, funding_col: str = "funding_rate") -> pd.DataFrame:
        """Calculate funding extreme flags.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            
        Returns:
            DataFrame with funding extreme flags
        """
        df = df.copy()
        
        # Extreme funding rates (top/bottom percentiles)
        for window in [24, 48, 72]:
            p95 = df[funding_col].rolling(window=window).quantile(0.95)
            p05 = df[funding_col].rolling(window=window).quantile(0.05)
            
            df[f"funding_extreme_high_{window}h"] = (df[funding_col] >= p95).astype(int)
            df[f"funding_extreme_low_{window}h"] = (df[funding_col] <= p05).astype(int)
        
        # Funding regime
        df["funding_regime"] = pd.cut(
            df[funding_col],
            bins=[-np.inf, -0.001, 0, 0.001, np.inf],
            labels=["very_negative", "negative", "positive", "very_positive"]
        ).astype(str)
        
        return df
    
    def calculate_funding_oi_interaction(self, df: pd.DataFrame, 
                                         funding_col: str = "funding_rate",
                                         oi_col: str = "open_interest") -> pd.DataFrame:
        """Calculate funding-OI interaction features.
        
        Args:
            df: DataFrame with funding and OI data
            funding_col: Column name for funding rate
            oi_col: Column name for open interest
            
        Returns:
            DataFrame with interaction features
        """
        df = df.copy()
        
        if oi_col not in df.columns:
            logger.warning(f"{oi_col} not found, skipping OI interaction features")
            return df
        
        # Funding rate * OI
        df["funding_oi_product"] = df[funding_col] * df[oi_col]
        
        # Funding rate / OI
        df["funding_oi_ratio"] = df[funding_col] / (df[oi_col] + 1e-10)
        
        # OI-weighted funding
        for window in [24, 48]:
            df[f"oi_weighted_funding_{window}h"] = (
                (df[funding_col] * df[oi_col]).rolling(window=window).sum() /
                df[oi_col].rolling(window=window).sum()
            )
        
        return df
    
    def engineer_all_features(self, df: pd.DataFrame, 
                              funding_col: str = "funding_rate",
                              oi_col: Optional[str] = "open_interest") -> pd.DataFrame:
        """Calculate all funding features.
        
        Args:
            df: DataFrame with funding data
            funding_col: Column name for funding rate
            oi_col: Column name for open interest (optional)
            
        Returns:
            DataFrame with all funding features
        """
        logger.info("Engineering funding features...")
        
        df = self.calculate_funding_level(df, funding_col)
        df = self.calculate_funding_change(df, funding_col)
        df = self.calculate_funding_zscore(df, funding_col)
        df = self.calculate_funding_persistence(df, funding_col)
        df = self.calculate_funding_extreme_flags(df, funding_col)
        
        if oi_col and oi_col in df.columns:
            df = self.calculate_funding_oi_interaction(df, funding_col, oi_col)
        
        feature_count = len([c for c in df.columns if "funding" in c])
        logger.info(f"Engineered {feature_count} funding features")
        
        return df


def engineer_funding_features(df: pd.DataFrame, 
                              funding_col: str = "funding_rate",
                              oi_col: Optional[str] = "open_interest") -> pd.DataFrame:
    """Convenience function to engineer all funding features.
    
    Args:
        df: DataFrame with funding data
        funding_col: Column name for funding rate
        oi_col: Column name for open interest
        
    Returns:
        DataFrame with all funding features
    """
    engineer = FundingFeatureEngineer()
    return engineer.engineer_all_features(df, funding_col, oi_col)