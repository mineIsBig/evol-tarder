"""Open interest feature engineering for BTC Alpha Engine."""
from typing import List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class OIFeatureEngineer:
    """Engineer open interest-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48, 72]  # hours
    
    def compute_oi_level(self, df: pd.DataFrame, oi_col: str = "open_interest") -> pd.DataFrame:
        """Compute OI level features.
        
        Args:
            df: DataFrame with OI data
            oi_col: Column name for open interest
            
        Returns:
            DataFrame with level features added
        """
        df = df.copy()
        
        # Current OI
        df["oi_current"] = df[oi_col]
        
        # OI normalized by recent history
        for window in self.windows:
            df[f"oi_norm_{window}h"] = df[oi_col] / df[oi_col].rolling(window=window).mean()
        
        # OI percentiles
        for window in self.windows:
            df[f"oi_pctile_{window}h"] = df[oi_col].rolling(window=window).apply(
                lambda x: pd.Series(x).rank(pct=True).iloc[-1]
            )
        
        return df
    
    def compute_oi_changes(self, df: pd.DataFrame, oi_col: str = "open_interest") -> pd.DataFrame:
        """Compute OI change features.
        
        Args:
            df: DataFrame with OI data
            oi_col: Column name for open interest
            
        Returns:
            DataFrame with change features added
        """
        df = df.copy()
        
        # First differences
        for lag in [1, 4, 8, 24]:
            df[f"oi_diff_{lag}h"] = df[oi_col].diff(lag)
        
        # Percentage changes
        for lag in [1, 4, 8, 24]:
            df[f"oi_pct_change_{lag}h"] = df[oi_col].pct_change(lag)
        
        # Rate of change
        df["oi_velocity"] = df[oi_col].diff()
        
        # Acceleration
        df["oi_acceleration"] = df["oi_velocity"].diff()
        
        return df
    
    def compute_oi_divergence(
        self,
        df: pd.DataFrame,
        oi_col: str = "open_interest",
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Compute OI-price divergence features.
        
        Args:
            df: DataFrame with OI and price data
            oi_col: Column name for open interest
            price_col: Column name for price
            
        Returns:
            DataFrame with divergence features added
        """
        df = df.copy()
        
        # Price changes
        price_change = df[price_col].pct_change()
        
        # OI changes
        oi_change = df[oi_col].pct_change()
        
        # Divergence: OI and price moving in opposite directions
        df["oi_price_divergence"] = np.sign(price_change) != np.sign(oi_change)
        
        # OI delta vs price delta correlation
        for window in [12, 24, 48]:
            df[f"oi_price_corr_{window}h"] = (
                price_change.rolling(window=window)
                .corr(oi_change)
            )
        
        # OI leading/lagging price
        for lag in [1, 4, 8]:
            df[f"oi_lead_price_{lag}h"] = (
                df[oi_col].shift(lag).pct_change() * df[price_col].pct_change()
            )
        
        return df
    
    def compute_oi_all_features(
        self,
        df: pd.DataFrame,
        oi_col: str = "open_interest",
        price_col: Optional[str] = "close"
    ) -> pd.DataFrame:
        """Compute all OI-based features.
        
        Args:
            df: DataFrame with OI data
            oi_col: Column name for open interest
            price_col: Optional column name for price (for divergence)
            
        Returns:
            DataFrame with all features added
        """
        df = df.copy()
        
        df = self.compute_oi_level(df, oi_col)
        df = self.compute_oi_changes(df, oi_col)
        
        if price_col and price_col in df.columns:
            df = self.compute_oi_divergence(df, oi_col, price_col)
        
        logger.info(f"Computed OI features: {len(df.columns)} total columns")
        
        return df


def compute_oi_features(
    df: pd.DataFrame,
    oi_col: str = "open_interest",
    price_col: Optional[str] = "close"
) -> pd.DataFrame:
    """Convenience function to compute all OI features.
    
    Args:
        df: DataFrame with OI data
        oi_col: Column name for open interest
        price_col: Optional column name for price
        
    Returns:
        DataFrame with all OI features
    """
    engineer = OIFeatureEngineer()
    return engineer.compute_oi_all_features(df, oi_col, price_col)
