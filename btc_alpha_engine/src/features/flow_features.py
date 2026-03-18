"""Taker flow feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.logging import get_logger

logger = get_logger(__name__)


class FlowFeatureEngineer:
    """Engineer taker buy/sell flow-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48, 72]
    
    def calculate_flow_level(self, df: pd.DataFrame, 
                             buy_col: str = "buy_volume",
                             sell_col: str = "sell_volume") -> pd.DataFrame:
        """Calculate flow level features.
        
        Args:
            df: DataFrame with flow data
            buy_col: Column name for buy volume
            sell_col: Column name for sell volume
            
        Returns:
            DataFrame with flow level features
        """
        df = df.copy()
        
        # Total volume
        df["flow_total_volume"] = df[buy_col] + df[sell_col]
        
        # Buy/Sell ratio
        df["flow_buy_sell_ratio"] = df[buy_col] / (df[sell_col] + 1e-10)
        
        # Buy percentage
        df["flow_buy_pct"] = df[buy_col] / (df["flow_total_volume"] + 1e-10)
        
        # Sell percentage
        df["flow_sell_pct"] = df[sell_col] / (df["flow_total_volume"] + 1e-10)
        
        # Net flow (buy - sell)
        df["flow_net"] = df[buy_col] - df[sell_col]
        
        # Net flow percentage
        df["flow_net_pct"] = df["flow_net"] / (df["flow_total_volume"] + 1e-10)
        
        return df
    
    def calculate_flow_change(self, df: pd.DataFrame,
                              buy_col: str = "buy_volume",
                              sell_col: str = "sell_volume") -> pd.DataFrame:
        """Calculate flow change features.
        
        Args:
            df: DataFrame with flow data
            buy_col: Column name for buy volume
            sell_col: Column name for sell volume
            
        Returns:
            DataFrame with flow change features
        """
        df = df.copy()
        
        # Changes in buy/sell volumes
        for lag in [1, 4, 8, 12, 24]:
            df[f"flow_buy_change_{lag}h"] = df[buy_col].diff(lag)
            df[f"flow_sell_change_{lag}h"] = df[sell_col].diff(lag)
        
        # Changes in ratios
        for lag in [1, 4, 8, 12, 24]:
            df[f"flow_ratio_change_{lag}h"] = df["flow_buy_sell_ratio"].diff(lag)
        
        # Acceleration of net flow
        df["flow_net_acceleration"] = df["flow_net"].diff().diff()
        
        return df
    
    def calculate_flow_divergence(self, df: pd.DataFrame,
                                  price_col: str = "close") -> pd.DataFrame:
        """Calculate flow-price divergence features.
        
        Args:
            df: DataFrame with flow and price data
            price_col: Column name for price
            
        Returns:
            DataFrame with flow divergence features
        """
        df = df.copy()
        
        if price_col not in df.columns:
            logger.warning(f"{price_col} not found, skipping flow divergence features")
            return df
        
        # Price return
        price_return = df[price_col].pct_change()
        
        # Flow-Price correlation
        for window in [12, 24, 48]:
            df[f"flow_price_corr_{window}h"] = df["flow_net"].rolling(window=window).corr(price_return)
        
        # Divergence signals
        df["flow_up_price_down"] = ((df["flow_net"] > 0) & (price_return < 0)).astype(int)
        df["flow_down_price_up"] = ((df["flow_net"] < 0) & (price_return > 0)).astype(int)
        
        # Divergence intensity
        for window in [6, 12, 24]:
            df[f"flow_divergence_intensity_{window}h"] = (
                df["flow_up_price_down"].rolling(window=window).sum() -
                df["flow_down_price_up"].rolling(window=window).sum()
            )
        
        return df
    
    def calculate_flow_regime(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate flow regime features.
        
        Args:
            df: DataFrame with flow data
            
        Returns:
            DataFrame with flow regime features
        """
        df = df.copy()
        
        # Flow regime classification
        conditions = [
            (df["flow_buy_sell_ratio"] > 1.5),
            (df["flow_buy_sell_ratio"] > 1.2),
            (df["flow_buy_sell_ratio"] < 0.67),
            (df["flow_buy_sell_ratio"] < 0.8)
        ]
        choices = ["strong_buy", "buy", "strong_sell", "sell"]
        df["flow_regime"] = np.select(conditions, choices, default="neutral")
        
        # Flow intensity percentiles
        for window in self.windows:
            df[f"flow_intensity_pctile_{window}h"] = df["flow_total_volume"].rolling(window=window).apply(
                lambda x: pd.Series(x).rank(pct=True).iloc[-1]
            )
        
        # Sustained flow periods
        for window in [6, 12, 24]:
            df[f"flow_buy_sustained_{window}h"] = (
                (df["flow_buy_sell_ratio"] > 1.2).astype(int)
                .rolling(window=window).sum()
            )
            df[f"flow_sell_sustained_{window}h"] = (
                (df["flow_buy_sell_ratio"] < 0.8).astype(int)
                .rolling(window=window).sum()
            )
        
        return df
    
    def engineer_all_features(self, df: pd.DataFrame,
                              buy_col: str = "buy_volume",
                              sell_col: str = "sell_volume",
                              price_col: Optional[str] = "close") -> pd.DataFrame:
        """Calculate all flow features.
        
        Args:
            df: DataFrame with flow data
            buy_col: Column name for buy volume
            sell_col: Column name for sell volume
            price_col: Column name for price (optional)
            
        Returns:
            DataFrame with all flow features
        """
        logger.info("Engineering flow features...")
        
        df = self.calculate_flow_level(df, buy_col, sell_col)
        df = self.calculate_flow_change(df, buy_col, sell_col)
        df = self.calculate_flow_regime(df)
        
        if price_col and price_col in df.columns:
            df = self.calculate_flow_divergence(df, price_col)
        
        feature_count = len([c for c in df.columns if "flow_" in c])
        logger.info(f"Engineered {feature_count} flow features")
        
        return df


def engineer_flow_features(df: pd.DataFrame,
                           buy_col: str = "buy_volume",
                           sell_col: str = "sell_volume",
                           price_col: Optional[str] = "close") -> pd.DataFrame:
    """Convenience function to engineer all flow features.
    
    Args:
        df: DataFrame with flow data
        buy_col: Column name for buy volume
        sell_col: Column name for sell volume
        price_col: Column name for price
        
    Returns:
        DataFrame with all flow features
    """
    engineer = FlowFeatureEngineer()
    return engineer.engineer_all_features(df, buy_col, sell_col, price_col)