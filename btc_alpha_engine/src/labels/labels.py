"""Label generation for BTC Alpha Engine.

Creates forward-return labels for training models.
"""
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class LabelGenerator:
    """Generate training labels from price data."""
    
    def __init__(self, horizons: List[int] = None):
        self.horizons = horizons or [1, 4, 8, 12, 24]  # hours
    
    def compute_forward_returns(
        self,
        df: pd.DataFrame,
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Compute forward returns at multiple horizons.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with forward return columns added
        """
        df = df.copy()
        
        for h in self.horizons:
            df[f"forward_return_{h}h"] = df[price_col].shift(-h) / df[price_col] - 1
        
        return df
    
    def compute_ternary_labels(
        self,
        df: pd.DataFrame,
        price_col: str = "close",
        threshold: float = 0.001
    ) -> pd.DataFrame:
        """Compute ternary labels (-1, 0, 1) based on forward returns.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            threshold: Minimum return threshold for non-zero label
            
        Returns:
            DataFrame with ternary label columns added
        """
        df = df.copy()
        
        for h in self.horizons:
            forward_return = df[price_col].shift(-h) / df[price_col] - 1
            
            # Ternary label: -1 (down), 0 (neutral), 1 (up)
            df[f"label_ternary_{h}h"] = np.where(
                forward_return > threshold,
                1,
                np.where(forward_return < -threshold, -1, 0)
            )
        
        return df
    
    def compute_mfe_mae(
        self,
        df: pd.DataFrame,
        price_col: str = "close",
        high_col: str = "high",
        low_col: str = "low"
    ) -> pd.DataFrame:
        """Compute Maximum Favorable Excursion (MFE) and
        Maximum Adverse Excursion (MAE).
        
        Args:
            df: DataFrame with OHLC data
            price_col: Column name for close price
            high_col: Column name for high price
            low_col: Column name for low price
            
        Returns:
            DataFrame with MFE/MAE columns added
        """
        df = df.copy()
        
        for h in self.horizons:
            # Get future prices
            future_highs = []
            future_lows = []
            
            for i in range(len(df)):
                if i + h >= len(df):
                    future_highs.append(np.nan)
                    future_lows.append(np.nan)
                else:
                    future_highs.append(df[high_col].iloc[i+1:i+h+1].max())
                    future_lows.append(df[low_col].iloc[i+1:i+h+1].min())
            
            df[f"future_high_{h}h"] = future_highs
            df[f"future_low_{h}h"] = future_lows
            
            # MFE: max favorable price movement
            df[f"mfe_{h}h"] = (df[f"future_high_{h}h"] - df[price_col]) / df[price_col]
            
            # MAE: max adverse price movement
            df[f"mae_{h}h"] = (df[price_col] - df[f"future_low_{h}h"]) / df[price_col]
        
        return df
    
    def compute_meta_labels(
        self,
        df: pd.DataFrame,
        price_col: str = "close",
        profit_threshold: float = 0.005,
        loss_threshold: float = -0.003
    ) -> pd.DataFrame:
        """Compute meta-labels for triple barrier method.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            profit_threshold: Profit taking level
            loss_threshold: Stop loss level
            
        Returns:
            DataFrame with meta-label columns added
        """
        df = df.copy()
        
        for h in self.horizons:
            forward_return = df[price_col].shift(-h) / df[price_col] - 1
            
            # Meta labels based on return thresholds
            df[f"label_meta_{h}h"] = np.where(
                forward_return > profit_threshold,
                1,  # Profit
                np.where(
                    forward_return < loss_threshold,
                    -1,  # Loss
                    0  # Neutral
                )
            )
            
            # Binary version (profitable or not)
            df[f"label_binary_{h}h"] = (forward_return > 0).astype(int)
        
        return df
    
    def compute_all_labels(
        self,
        df: pd.DataFrame,
        price_col: str = "close",
        high_col: str = "high",
        low_col: str = "low",
        ternary_threshold: float = 0.001
    ) -> pd.DataFrame:
        """Compute all label types.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            high_col: Column name for high price
            low_col: Column name for low price
            ternary_threshold: Threshold for ternary labels
            
        Returns:
            DataFrame with all label columns added
        """
        df = df.copy()
        
        # Forward returns
        df = self.compute_forward_returns(df, price_col)
        
        # Ternary labels
        df = self.compute_ternary_labels(df, price_col, ternary_threshold)
        
        # MFE/MAE
        if high_col in df.columns and low_col in df.columns:
            df = self.compute_mfe_mae(df, price_col, high_col, low_col)
        
        # Meta labels
        df = self.compute_meta_labels(df, price_col)
        
        logger.info(f"Generated labels for horizons: {self.horizons}")
        
        return df
    
    def get_label_columns(self) -> List[str]:
        """Get list of label column names.
        
        Returns:
            List of label column names
        """
        columns = []
        
        for h in self.horizons:
            columns.extend([
                f"forward_return_{h}h",
                f"label_ternary_{h}h",
                f"label_meta_{h}h",
                f"label_binary_{h}h",
                f"mfe_{h}h",
                f"mae_{h}h",
            ])
        
        return columns


def generate_labels(
    df: pd.DataFrame,
    horizons: List[int] = None,
    price_col: str = "close",
    high_col: str = "high",
    low_col: str = "low"
) -> pd.DataFrame:
    """Convenience function to generate all labels.
    
    Args:
        df: DataFrame with price data
        horizons: List of forecast horizons in hours
        price_col: Column name for price
        high_col: Column name for high price
        low_col: Column name for low price
        
    Returns:
        DataFrame with all labels
    """
    generator = LabelGenerator(horizons)
    return generator.compute_all_labels(df, price_col, high_col, low_col)
