"""Open Interest feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class OIFeatureEngineer:
    """Engineer open interest-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48, 72]
    
    def calculate_oi_level(self, df: pd.DataFrame, oi_col: str = "open_interest") -> pd.DataFrame:
        """Calculate OI level features.
        
        Args:
            df: DataFrame with OI data
            oi_col: Column name for open interest
            
        Returns:
            DataFrame with OI level features
        """
        df = df.copy()
        
        # Raw OI
        df["oi_raw"] = df[oi_col]
        
        # OI normalized by recent average
        for window in self.windows:
            df[f"oi_norm_{window}h"] = df[oi_col] / df[oi_col].rolling(window=window).mean()
        
        # OI percentiles
        for window in self.windows:
            df[f"oi_pctile_{window}h"] = df[oi_col].rolling(window=window).apply(
                lambda x: pd.Series(x).rank(pct=True).iloc[-1]
            )
        
        return df
    
    def calculate_oi_change(self, df: pd.DataFrame, oi_col: str = "open_interest") -> pd.DataFrame:
        """Calculate OI change features.
        
        Args:
            df: DataFrame with OI data
            oi_col: Column name for open interest
            
        Returns:
            DataFrame with OI change features
        """
        df = df.copy()
        
        # First differences
        for lag in [1, 4, 8, 12, 24]:
            df[f"oi_change_{lag}h"] = df[oi_col].diff(lag)
        
        # Percentage changes
        for lag in [1, 4, 8, 12, 24]:
            df[f"oi_pct_change_{lag}h"] = df[oi_col].pct_change(lag)
        
        # OI velocity (change rate)
        for window in [6, 12, 24]:
            df[f"oi_velocity_{window}h"] = df[f"oi_change_1h"].rolling(window=window).mean()
        
        return df
    
    def calculate_oi_acceleration(self, df: pd.DataFrame, oi_col: str = "open_interest") -> pd.DataFrame:
        """Calculate OI acceleration features.
        
        Args:
            df: DataFrame with OI data
            oi_col: Column name for open interest
            
        Returns:
            DataFrame with OI acceleration features
        """
        df = df.copy()
        
        # Second differences (acceleration)
        df["oi_acceleration"] = df[oi_col].diff().diff()
        
        # Rolling acceleration
        for window in [6, 12, 24]:
            df[f"oi_acceleration_{window}h"] = df["oi_acceleration"].rolling(window=window).mean()
        
        return df
    
    def calculate_oi_divergence(self, df: pd.DataFrame, 
                                   oi_col: str = "open_interest",
                                   price_col: str = "close") -> pd.DataFrame:
        """Calculate OI-price divergence features.
        
        Args:
            df: DataFrame with OI and price data
            oi_col: Column name for open interest
            price_col: Column name for price
            
        Returns:
            DataFrame with OI divergence features
        """
        df = df.copy()
        
        if price_col not in df.columns:
            logger.warning(f"{price_col} not found, skipping OI divergence features")
            return df
        
        # Calculate returns
        price_return = df[price_col].pct_change()
        oi_change = df[oi_col].pct_change()
        
        # OI-Price correlation
        for window in [12, 24, 48]:
            df[f"oi_price_corr_{window}h"] = df[oi_col].rolling(window=window).corr(df[price_col])
        
        # Divergence signals
        df["oi_up_price_down"] = ((oi_change > 0) & (price_return < 0)).astype(int)
        df["oi_down_price_up"] = ((oi_change < 0) & (price_return > 0)).astype(int)
        
        # Divergence intensity
        for window in [6, 12, 24]:
            df[f"oi_divergence_intensity_{window}h"] = (
                df["oi_up_price_down"].rolling(window=window).sum() -
                df["oi_down_price_up"].rolling(window=window).sum()
            )
        
        return df
    
    def engineer_all_features(self, df: pd.DataFrame, 
                              oi_col: str = "open_interest",
                              price_col: Optional[str] = "close") -> pd.DataFrame:
        """Calculate all OI features.
        
        Args:
            df: DataFrame with OI data
            oi_col: Column name for open interest
            price_col: Column name for price (optional)
            
        Returns:
            DataFrame with all OI features
        """
        logger.info("Engineering OI features...")
        
        df = self.calculate_oi_level(df, oi_col)
        df = self.calculate_oi_change(df, oi_col)
        df = self.calculate_oi_acceleration(df, oi_col)
        
        if price_col and price_col in df.columns:
            df = self.calculate_oi_divergence(df, oi_col, price_col)
        
        feature_count = len([c for c in df.columns if "oi_" in c])
        logger.info(f"Engineered {feature_count} OI features")
        
        return df


def engineer_oi_features(df: pd.DataFrame, 
                         oi_col: str = "open_interest",
                         price_col: Optional[str] = "close") -> pd.DataFrame:
    """Convenience function to engineer all OI features.
    
    Args:
        df: DataFrame with OI data
        oi_col: Column name for open interest
        price_col: Column name for price
        
    Returns:
        DataFrame with all OI features
    """
    engineer = OIFeatureEngineer()
    return engineer.engineer_all_features(df, oi_col, price_col)