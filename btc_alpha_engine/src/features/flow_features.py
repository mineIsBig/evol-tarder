"""Taker flow feature engineering for BTC Alpha Engine."""
from typing import List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class FlowFeatureEngineer:
    """Engineer taker buy/sell flow-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48]  # hours
    
    def compute_flow_ratios(
        self,
        df: pd.DataFrame,
        buy_col: str = "taker_buy_volume",
        sell_col: str = "taker_sell_volume"
    ) -> pd.DataFrame:
        """Compute taker flow ratio features.
        
        Args:
            df: DataFrame with taker flow data
            buy_col: Column name for buy volume
            sell_col: Column name for sell volume
            
        Returns:
            DataFrame with ratio features added
        """
        df = df.copy()
        
        # Total volume
        df["flow_total"] = df[buy_col] + df[sell_col]
        
        # Buy ratio
        df["flow_buy_ratio"] = df[buy_col] / (df["flow_total"] + 1e-10)
        
        # Sell ratio
        df["flow_sell_ratio"] = df[sell_col] / (df["flow_total"] + 1e-10)
        
        # Buy/sell imbalance
        df["flow_imbalance"] = df[buy_col] - df[sell_col]
        
        # Net flow ratio
        df["flow_net_ratio"] = df["flow_imbalance"] / (df["flow_total"] + 1e-10)
        
        return df
    
    def compute_flow_changes(
        self,
        df: pd.DataFrame,
        buy_col: str = "taker_buy_volume",
        sell_col: str = "taker_sell_volume"
    ) -> pd.DataFrame:
        """Compute taker flow change features.
        
        Args:
            df: DataFrame with taker flow data
            buy_col: Column name for buy volume
            sell_col: Column name for sell volume
            
        Returns:
            DataFrame with change features added
        """
        df = df.copy()
        
        # Buy flow changes
        for lag in [1, 4, 8, 24]:
            df[f"flow_buy_diff_{lag}h"] = df[buy_col].diff(lag)
            df[f"flow_buy_pct_change_{lag}h"] = df[buy_col].pct_change(lag)
        
        # Sell flow changes
        for lag in [1, 4, 8, 24]:
            df[f"flow_sell_diff_{lag}h"] = df[sell_col].diff(lag)
            df[f"flow_sell_pct_change_{lag}h"] = df[sell_col].pct_change(lag)
        
        # Flow velocity
        df["flow_buy_velocity"] = df[buy_col].diff()
        df["flow_sell_velocity"] = df[sell_col].diff()
        
        return df
    
    def compute_flow_divergence(
        self,
        df: pd.DataFrame,
        buy_col: str = "taker_buy_volume",
        sell_col: str = "taker_sell_volume",
        price_col: str = "close"
    ) -> pd.DataFrame:
        """Compute flow-price divergence features.
        
        Args:
            df: DataFrame with flow and price data
            buy_col: Column name for buy volume
            sell_col: Column name for sell volume
            price_col: Column name for price
            
        Returns:
            DataFrame with divergence features added
        """
        df = df.copy()
        
        if price_col not in df.columns:
            logger.warning(f"Price column {price_col} not found, skipping divergence features")
            return df
        
        # Price changes
        price_change = df[price_col].pct_change()
        
        # Flow changes
        flow_total = df[buy_col] + df[sell_col]
        flow_change = flow_total.pct_change()
        
        # Flow-price correlation
        for window in [12, 24, 48]:
            df[f"flow_price_corr_{window}h"] = (
                price_change.rolling(window=window)
                .corr(flow_change)
            )
        
        # Buy pressure vs price
        buy_pressure = df[buy_col] / (flow_total + 1e-10)
        for window in [12, 24]:
            df[f"buy_pressure_price_corr_{window}h"] = (
                buy_pressure.rolling(window=window)
                .corr(price_change)
            )
        
        # Divergence flag: high buy pressure but price falling
        df["flow_price_divergence_bull"] = (
            (buy_pressure > 0.6) & (price_change < 0)
        ).astype(int)
        
        # Divergence flag: high sell pressure but price rising
        df["flow_price_divergence_bear"] = (
            (buy_pressure < 0.4) & (price_change > 0)
        ).astype(int)
        
        return df
    
    def compute_flow_momentum(
        self,
        df: pd.DataFrame,
        buy_col: str = "taker_buy_volume",
        sell_col: str = "taker_sell_volume"
    ) -> pd.DataFrame:
        """Compute taker flow momentum features.
        
        Args:
            df: DataFrame with taker flow data
            buy_col: Column name for buy volume
            sell_col: Column name for sell volume
            
        Returns:
            DataFrame with momentum features added
        """
        df = df.copy()
        
        # Cumulative flow over windows
        for window in self.windows:
            df[f"flow_buy_cum_{window}h"] = df[buy_col].rolling(window=window).sum()
            df[f"flow_sell_cum_{window}h"] = df[sell_col].rolling(window=window).sum()
        
        # Flow moving averages
        for window in self.windows:
            df[f"flow_buy_ma_{window}h"] = df[buy_col].rolling(window=window).mean()
            df[f"flow_sell_ma_{window}h"] = df[sell_col].rolling(window=window).mean()
        
        # Flow trend (slope of MA)
        for window in self.windows:
            df[f"flow_buy_trend_{window}h"] = (
                df[f"flow_buy_ma_{window}h"].diff(window) / window
            )
        
        return df
    
    def compute_all_features(
        self,
        df: pd.DataFrame,
        buy_col: str = "taker_buy_volume",
        sell_col: str = "taker_sell_volume",
        price_col: Optional[str] = "close"
    ) -> pd.DataFrame:
        """Compute all taker flow-based features.
        
        Args:
            df: DataFrame with taker flow data
            buy_col: Column name for buy volume
            sell_col: Column name for sell volume
            price_col: Optional column name for price
            
        Returns:
            DataFrame with all features added
        """
        df = df.copy()
        
        df = self.compute_flow_ratios(df, buy_col, sell_col)
        df = self.compute_flow_changes(df, buy_col, sell_col)
        df = self.compute_flow_momentum(df, buy_col, sell_col)
        
        if price_col and price_col in df.columns:
            df = self.compute_flow_divergence(df, buy_col, sell_col, price_col)
        
        logger.info(f"Computed flow features: {len(df.columns)} total columns")
        
        return df


def compute_flow_features(
    df: pd.DataFrame,
    buy_col: str = "taker_buy_volume",
    sell_col: str = "taker_sell_volume",
    price_col: Optional[str] = "close"
) -> pd.DataFrame:
    """Convenience function to compute all flow features.
    
    Args:
        df: DataFrame with taker flow data
        buy_col: Column name for buy volume
        sell_col: Column name for sell volume
        price_col: Optional column name for price
        
    Returns:
        DataFrame with all flow features
    """
    engineer = FlowFeatureEngineer()
    return engineer.compute_all_features(df, buy_col, sell_col, price_col)
