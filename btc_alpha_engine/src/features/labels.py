"""Label engineering for BTC Alpha Engine."""
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from src.common.logging import get_logger
from src.common.types import Side

logger = get_logger(__name__)


class LabelEngineer:
    """Engineer labels for model training."""
    
    def __init__(self, horizons: List[int] = None):
        self.horizons = horizons or [1, 4, 8, 12, 24]
    
    def calculate_forward_returns(
        self, 
        df: pd.DataFrame, 
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Calculate forward returns at multiple horizons.
        
        Args:
            df: DataFrame with price data
            price_col: Column name for price
            
        Returns:
            DataFrame with forward return columns
        """
        df = df.copy()
        
        for h in self.horizons:
            df[f"forward_return_{h}h"] = df[price_col].shift(-h) / df[price_col] - 1
        
        logger.info("Calculated forward returns", horizons=self.horizons)
        return df
    
    def calculate_ternary_labels(
        self, 
        df: pd.DataFrame, 
        threshold: float = 0.001
    ) -> pd.DataFrame:
        """Calculate ternary labels (-1, 0, 1) based on forward returns.
        
        Args:
            df: DataFrame with forward returns
            threshold: Minimum return threshold for non-zero label
            
        Returns:
            DataFrame with ternary label columns
        """
        df = df.copy()
        
        for h in self.horizons:
            ret_col = f"forward_return_{h}h"
            label_col = f"label_ternary_{h}h"
            
            if ret_col in df.columns:
                df[label_col] = np.where(
                    df[ret_col] > threshold, 1,
                    np.where(df[ret_col] < -threshold, -1, 0)
                )
        
        logger.info("Calculated ternary labels", threshold=threshold)
        return df
    
    def calculate_mfe_mae(
        self, 
        df: pd.DataFrame, 
        price_col: str = "close",
        high_col: str = "high",
        low_col: str = "low"
    ) -> pd.DataFrame:
        """Calculate Maximum Favorable Excursion (MFE) and 
        Maximum Adverse Excursion (MAE).
        
        Args:
            df: DataFrame with OHLC data
            price_col: Column name for entry price
            high_col: Column name for high prices
            low_col: Column name for low prices
            
        Returns:
            DataFrame with MFE/MAE columns
        """
        df = df.copy()
        
        for h in self.horizons:
            mfe_col = f"mfe_{h}h"
            mae_col = f"mae_{h}h"
            
            # Calculate rolling max high and min low over horizon
            future_highs = df[high_col].rolling(window=h).max().shift(-h)
            future_lows = df[low_col].rolling(window=h).min().shift(-h)
            
            # MFE: Max favorable move from entry
            df[mfe_col] = (future_highs - df[price_col]) / df[price_col]
            
            # MAE: Max adverse move from entry
            df[mae_col] = (df[price_col] - future_lows) / df[price_col]
        
        logger.info("Calculated MFE/MAE", horizons=self.horizons)
        return df
    
    def calculate_meta_labels(
        self, 
        df: pd.DataFrame, 
        profit_threshold: float = 0.01,
        loss_threshold: float = 0.005
    ) -> pd.DataFrame:
        """Calculate meta-labels using triple barrier method.
        
        Args:
            df: DataFrame with price and MFE/MAE data
            profit_threshold: Profit taking threshold
            loss_threshold: Stop loss threshold
            
        Returns:
            DataFrame with meta-label columns
        """
        df = df.copy()
        
        for h in self.horizons:
            mfe_col = f"mfe_{h}h"
            mae_col = f"mae_{h}h"
            meta_col = f"label_meta_{h}h"
            
            if mfe_col in df.columns and mae_col in df.columns:
                # Meta-label: 1 if profit target hit before stop loss
                df[meta_col] = np.where(
                    df[mfe_col] >= profit_threshold, 1,
                    np.where(df[mae_col] >= loss_threshold, 0, 0)
                )
        
        logger.info("Calculated meta labels", 
                   profit_threshold=profit_threshold, 
                   loss_threshold=loss_threshold)
        return df
    
    def engineer_labels(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all labels.
        
        Args:
            df: DataFrame with price data
            
        Returns:
            DataFrame with all label columns
        """
        logger.info("Starting label engineering", rows=len(df))
        
        df = df.copy()
        
        # Forward returns
        df = self.calculate_forward_returns(df)
        
        # Ternary labels
        df = self.calculate_ternary_labels(df)
        
        # MFE/MAE
        df = self.calculate_mfe_mae(df)
        
        # Meta labels
        df = self.calculate_meta_labels(df)
        
        logger.info(
            "Label engineering complete",
            rows=len(df),
            label_columns=len([c for c in df.columns if "label" in c]),
        )
        
        return df
    
    def get_label_columns(self, df: pd.DataFrame, label_type: str = "ternary") -> List[str]:
        """Get label columns of a specific type.
        
        Args:
            df: DataFrame with labels
            label_type: Type of label (ternary, meta, forward_return)
            
        Returns:
            List of label column names
        """
        prefix = f"label_{label_type}_"
        return [col for col in df.columns if col.startswith(prefix)]