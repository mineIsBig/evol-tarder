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
        
        # Check for liquidation columns
        long_col = None
        short_col = None
        
        for col in df.columns:
            if "long_liquidation" in col.lower():
                long_col = col
            if "short_liquidation" in col.lower():
                short_col = col
        
        if long_col is None or short_col is None:
            logger.warning("Liquidation columns not found")
            return df
        
        # Fill NaN with 0
        df[long_col] = df[long_col].fillna(0)
        df[short_col] = df[short_col].fillna(0)
        
        # Imbalance ratio
        total = df[long_col] + df[short_col]
        df["liq_imbalance_ratio"] = (df[long_col] - df[short_col]) / total.replace(0, 1)
        
        # Long/short dominance
        df["liq_long_dominant"] = (df[long_col] > df[short_col] * 2).astype(int)
        df["liq_short_dominant"] = (df[short_col] > df[long_col] * 2).astype(int)
        
        logger.info("Calculated liquidation imbalance features")
        return df
    
    def calculate_liquidation_shock(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation shock features."""
        df = df.copy()
        
        # Find total liquidation column
        total_col = None
        for col in df.columns:
            if "total_liquidation" in col.lower():
                total_col = col
                break
        
        if total_col is None:
            # Try to construct from long/short
            long_col = None
            short_col = None
            for col in df.columns:
                if "long_liquidation" in col.lower():
                    long_col = col
                if "short_liquidation" in col.lower():
                    short_col = col
            
            if long_col and short_col:
                df["total_liquidation_usd"] = df[long_col].fillna(0) + df[short_col].fillna(0)
                total_col = "total_liquidation_usd"
            else:
                logger.warning("No liquidation columns found")
                return df
        
        df[total_col] = df[total_col].fillna(0)
        
        # Shock detection (z-score)
        for window in self.windows:
            rolling_mean = df[total_col].rolling(window).mean()
            rolling_std = df[total_col].rolling(window).std()
            df[f"liq_shock_zscore_{window}h"] = (df[total_col] - rolling_mean) / rolling_std.replace(0, np.nan)
        
        # Shock flags
        df["liq_shock_extreme"] = (df[total_col] > df[total_col].quantile(0.99)).astype(int)
        
        logger.info("Calculated liquidation shock features")
        return df
    
    def calculate_liquidation_cascade(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation cascade features."""
        df = df.copy()
        
        # Find total liquidation column
        total_col = None
        for col in df.columns:
            if "total_liquidation" in col.lower():
                total_col = col
                break
        
        if total_col is None:
            return df
        
        df[total_col] = df[total_col].fillna(0)
        
        # Consecutive high liquidation periods
        threshold = df[total_col].quantile(0.9)
        df["liq_high"] = (df[total_col] > threshold).astype(int)
        
        # Cascade detection (3+ consecutive high periods)
        df["liq_cascade"] = df["liq_high"].rolling(3).sum() >= 3
        
        # Cumulative liquidation over window
        for window in [6, 12, 24]:
            df[f"liq_cumulative_{window}h"] = df[total_col].rolling(window).sum()
        
        logger.info("Calculated liquidation cascade features")
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all liquidation-based features."""
        df = df.copy()
        
        df = self.calculate_liquidation_imbalance(df)
        df = self.calculate_liquidation_shock(df)
        df = self.calculate_liquidation_cascade(df)
        
        logger.info("Engineered all liquidation features")
        return df