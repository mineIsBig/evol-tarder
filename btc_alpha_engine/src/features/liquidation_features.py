"""Liquidation feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class LiquidationFeatureEngineer:
    """Engineer liquidation-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48, 72]
    
    def calculate_liquidation_level(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation level features.
        
        Args:
            df: DataFrame with liquidation data
            
        Returns:
            DataFrame with liquidation level features
        """
        df = df.copy()
        
        # Total liquidation
        if "total_liquidation_quantity" in df.columns:
            df["liq_total"] = df["total_liquidation_quantity"]
        else:
            # Calculate from long and short
            long_liq = df.get("long_liquidation_quantity", 0)
            short_liq = df.get("short_liquidation_quantity", 0)
            df["liq_total"] = long_liq + short_liq
        
        # Long liquidation
        df["liq_long"] = df.get("long_liquidation_quantity", 0)
        
        # Short liquidation
        df["liq_short"] = df.get("short_liquidation_quantity", 0)
        
        # Net liquidation (long - short)
        df["liq_net"] = df["liq_long"] - df["liq_short"]
        
        return df
    
    def calculate_liquidation_imbalance(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation imbalance features.
        
        Args:
            df: DataFrame with liquidation data
            
        Returns:
            DataFrame with liquidation imbalance features
        """
        df = df.copy()
        
        # Long/short ratio
        df["liq_long_short_ratio"] = np.where(
            df["liq_short"] > 0,
            df["liq_long"] / df["liq_short"],
            np.inf if df["liq_long"].iloc[0] > 0 else 0
        )
        
        # Imbalance score (-1 to 1, where -1 is all short, 1 is all long)
        total = df["liq_long"] + df["liq_short"]
        df["liq_imbalance_score"] = np.where(
            total > 0,
            (df["liq_long"] - df["liq_short"]) / total,
            0
        )
        
        # Dominant side
        df["liq_dominant_side"] = np.where(
            df["liq_long"] > df["liq_short"], "long", "short"
        )
        
        return df
    
    def calculate_liquidation_shock(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation shock features (sudden spikes).
        
        Args:
            df: DataFrame with liquidation data
            
        Returns:
            DataFrame with liquidation shock features
        """
        df = df.copy()
        
        # Rolling statistics
        for window in self.windows:
            mean = df["liq_total"].rolling(window=window).mean()
            std = df["liq_total"].rolling(window=window).std()
            
            # Z-score of current liquidation
            df[f"liq_shock_zscore_{window}h"] = (df["liq_total"] - mean) / (std + 1e-10)
            
            # Shock flag (z-score > 3)
            df[f"liq_shock_flag_{window}h"] = (df[f"liq_shock_zscore_{window}h"] > 3).astype(int)
        
        # Percentile-based shock detection
        for window in [24, 48]:
            p99 = df["liq_total"].rolling(window=window).quantile(0.99)
            df[f"liq_shock_extreme_{window}h"] = (df["liq_total"] >= p99).astype(int)
        
        return df
    
    def calculate_liquidation_cascade(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidation cascade features (consecutive large liquidations).
        
        Args:
            df: DataFrame with liquidation data
            
        Returns:
            DataFrame with liquidation cascade features
        """
        df = df.copy()
        
        # Define large liquidation threshold (95th percentile)
        for window in [24, 48]:
            threshold = df["liq_total"].rolling(window=window).quantile(0.95)
            
            # Flag large liquidations
            large_liq = df["liq_total"] >= threshold
            
            # Cascade detection (consecutive large liquidations)
            df[f"liq_cascade_{window}h"] = (
                large_liq & large_liq.shift(1) & large_liq.shift(2)
            ).astype(int)
            
            # Cascade intensity
            df[f"liq_cascade_intensity_{window}h"] = (
                large_liq.rolling(window=6).sum()
            )
        
        # Liquidation clustering
        for window in [6, 12, 24]:
            df[f"liq_cluster_{window}h"] = (
                (df["liq_total"] > df["liq_total"].rolling(window=window).mean()).astype(int)
                .rolling(window=window).sum()
            )
        
        return df
    
    def calculate_liquidation_flow_interaction(self, df: pd.DataFrame,
                                                 flow_col: str = "buy_sell_ratio") -> pd.DataFrame:
        """Calculate liquidation-flow interaction features.
        
        Args:
            df: DataFrame with liquidation and flow data
            flow_col: Column name for buy/sell ratio
            
        Returns:
            DataFrame with interaction features
        """
        df = df.copy()
        
        if flow_col not in df.columns:
            logger.warning(f"{flow_col} not found, skipping flow interaction features")
            return df
        
        # Liquidation * Flow interaction
        df["liq_flow_interaction"] = df["liq_total"] * df[flow_col]
        
        # Liquidation during high flow periods
        flow_high = df[flow_col] > df[flow_col].rolling(window=24).quantile(0.9)
        df["liq_during_high_flow"] = df["liq_total"] * flow_high.astype(int)
        
        # Liquidation-flow correlation
        for window in [12, 24, 48]:
            df[f"liq_flow_corr_{window}h"] = df["liq_total"].rolling(window=window).corr(df[flow_col])
        
        return df
    
    def engineer_all_features(self, df: pd.DataFrame,
                              flow_col: Optional[str] = "buy_sell_ratio") -> pd.DataFrame:
        """Calculate all liquidation features.
        
        Args:
            df: DataFrame with liquidation data
            flow_col: Column name for flow ratio (optional)
            
        Returns:
            DataFrame with all liquidation features
        """
        logger.info("Engineering liquidation features...")
        
        df = self.calculate_liquidation_level(df)
        df = self.calculate_liquidation_imbalance(df)
        df = self.calculate_liquidation_shock(df)
        df = self.calculate_liquidation_cascade(df)
        
        if flow_col and flow_col in df.columns:
            df = self.calculate_liquidation_flow_interaction(df, flow_col)
        
        feature_count = len([c for c in df.columns if "liq_" in c])
        logger.info(f"Engineered {feature_count} liquidation features")
        
        return df


def engineer_liquidation_features(df: pd.DataFrame,
                                  flow_col: Optional[str] = "buy_sell_ratio") -> pd.DataFrame:
    """Convenience function to engineer all liquidation features.
    
    Args:
        df: DataFrame with liquidation data
        flow_col: Column name for flow ratio
        
    Returns:
        DataFrame with all liquidation features
    """
    engineer = LiquidationFeatureEngineer()
    return engineer.engineer_all_features(df, flow_col)