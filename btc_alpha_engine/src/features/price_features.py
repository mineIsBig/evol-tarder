"""Price-based feature engineering for BTC Alpha Engine."""
from typing import List, Optional, Dict, Any

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class PriceFeatureEngineer:
    """Engineer price-based features."""
    
    def __init__(self):
        self.horizons = [1, 4, 8, 12, 24]  # hours
        self.vol_windows = [6, 12, 24, 48, 72]  # hours
    
    def compute_returns(self, df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
        """Compute returns at multiple horizons.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with return features added
        """
        df = df.copy()
        
        for h in self.horizons:
            df[f"return_{h}h"] = df[price_col].pct_change(h)
        
        return df
    
    def compute_log_returns(self, df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
        """Compute log returns at multiple horizons.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with log return features added
        """
        df = df.copy()
        
        log_price = np.log(df[price_col])
        
        for h in self.horizons:
            df[f"log_return_{h}h"] = log_price.diff(h)
        
        return df
    
    def compute_realized_volatility(
        self,
        df: pd.DataFrame,
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Compute realized volatility at multiple windows.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with volatility features added
        """
        df = df.copy()
        
        # Compute hourly returns
        returns = df[price_col].pct_change()
        
        for window in self.vol_windows:
            # Annualized realized volatility
            df[f"realized_vol_{window}h"] = (
                returns.rolling(window=window).std() * np.sqrt(365 * 24)
            )
        
        return df
    
    def compute_price_momentum(
        self,
        df: pd.DataFrame,
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Compute price momentum indicators.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with momentum features added
        """
        df = df.copy()
        
        # Simple moving averages
        for window in [6, 12, 24, 48]:
            df[f"sma_{window}h"] = df[price_col].rolling(window=window).mean()
            df[f"ema_{window}h"] = df[price_col].ewm(span=window).mean()
        
        # Price distance from moving averages
        for window in [6, 12, 24, 48]:
            df[f"dist_sma_{window}h"] = (
                (df[price_col] - df[f"sma_{window}h"]) / df[f"sma_{window}h"]
            )
        
        # Rate of change
        for h in [1, 4, 8, 24]:
            df[f"roc_{h}h"] = df[price_col].pct_change(h)
        
        return df
    
    def compute_volatility_features(
        self,
        df: pd.DataFrame,
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Compute volatility-based features.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with volatility features added
        """
        df = df.copy()
        
        # True Range
        high = df.get("high", df[price_col])
        low = df.get("low", df[price_col])
        prev_close = df[price_col].shift(1)
        
        tr1 = high - low
        tr2 = (high - prev_close).abs()
        tr3 = (low - prev_close).abs()
        
        df["true_range"] = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Average True Range
        for window in [6, 12, 24]:
            df[f"atr_{window}h"] = df["true_range"].rolling(window=window).mean()
        
        # Bollinger Bands
        for window in [20, 50]:
            sma = df[price_col].rolling(window=window).mean()
            std = df[price_col].rolling(window=window).std()
            
            df[f"bb_upper_{window}h"] = sma + 2 * std
            df[f"bb_lower_{window}h"] = sma - 2 * std
            df[f"bb_width_{window}h"] = (df[f"bb_upper_{window}h"] - df[f"bb_lower_{window}h"]) / sma
            df[f"bb_position_{window}h"] = (df[price_col] - df[f"bb_lower_{window}h"]) / (df[f"bb_upper_{window}h"] - df[f"bb_lower_{window}h"])
        
        return df
    
    def compute_all_features(
        self,
        df: pd.DataFrame,
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Compute all price-based features.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with all features added
        """
        df = df.copy()
        
        df = self.compute_returns(df, price_col)
        df = self.compute_log_returns(df, price_col)
        df = self.compute_realized_volatility(df, price_col)
        df = self.compute_price_momentum(df, price_col)
        df = self.compute_volatility_features(df, price_col)
        
        logger.info(f"Computed price features: {len(df.columns)} total columns")
        
        return df


def compute_price_features(df: pd.DataFrame, price_col: str = "close") -> pd.DataFrame:
    """Convenience function to compute all price features.
    
    Args:
        df: DataFrame with price data
        price_col: Column name for price
        
    Returns:
        DataFrame with all price features
    """
    engineer = PriceFeatureEngineer()
    return engineer.compute_all_features(df, price_col)
