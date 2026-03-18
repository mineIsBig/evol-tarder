"""Taker flow feature engineering for BTC Alpha Engine."""
from typing import List, Optional

import numpy as np
import pandas as pd

from src.common.logging import get_logger

logger = get_logger(__name__)


class FlowFeatureEngineer:
    """Engineer taker buy/sell flow-based features."""
    
    def __init__(self):
        self.windows = [6, 12, 24, 48]
    
    def calculate_flow_ratios(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate taker flow ratio features."""
        df = df.copy()
        
        # Check for flow columns
        buy_col = None
        sell_col = None
        ratio_col = None
        
        for col in df.columns:
            if "buy_volume" in col.lower() or "taker_buy" in col.lower():
                buy_col = col
            if "sell_volume" in col.lower() or "taker_sell" in col.lower():
                sell_col = col
            if "buy_sell_ratio" in col.lower() or "taker_ratio" in col.lower():
                ratio_col = col
        
        if buy_col is None or sell_col is None:
            logger.warning("Taker flow columns not found")
            return df
        
        # Fill NaN with 0
        df[buy_col] = df[buy_col].fillna(0)
        df[sell_col] = df[sell_col].fillna(0)
        
        # Total volume
        df["taker_total_volume"] = df[buy_col] + df[sell_col]
        
        # Buy/sell ratio (if not already present)
        if ratio_col is None:
            df["taker_buy_ratio"] = df[buy_col] / df["taker_total_volume"].replace(0, 1)
        else:
            df["taker_buy_ratio"] = df[ratio_col]
        
        # Sell/buy ratio
        df["taker_sell_ratio"] = df[sell_col] / df["taker_total_volume"].replace(0, 1)
        
        # Imbalance
        df["taker_imbalance"] = df[buy_col] - df[sell_col]
        df["taker_imbalance_pct"] = df["taker_imbalance"] / df["taker_total_volume"].replace(0, 1)
        
        logger.info("Calculated flow ratio features")
        return df
    
    def calculate_flow_divergence(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate flow-price divergence features."""
        df = df.copy()
        
        if "taker_buy_ratio" not in df.columns or "close" not in df.columns:
            return df
        
        # Price change
        df["price_change_24h"] = df["close"].pct_change(24)
        
        # Flow change
        df["flow_change_24h"] = df["taker_buy_ratio"].diff(24)
        
        # Divergence: buying pressure but price falling
        df["flow_bullish_price_bearish"] = (
            (df["taker_buy_ratio"] > 0.6) & (df["price_change_24h"] < 0)
        ).astype(int)
        
        # Divergence: selling pressure but price rising
        df["flow_bearish_price_bullish"] = (
            (df["taker_buy_ratio"] < 0.4) & (df["price_change_24h"] > 0)
        ).astype(int)
        
        logger.info("Calculated flow divergence features")
        return df
    
    def calculate_flow_momentum(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate flow momentum features."""
        df = df.copy()
        
        if "taker_buy_ratio" not in df.columns:
            return df
        
        # Flow moving averages
        for window in self.windows:
            df[f"flow_sma_{window}h"] = df["taker_buy_ratio"].rolling(window).mean()
            df[f"flow_std_{window}h"] = df["taker_buy_ratio"].rolling(window).std()
        
        # Flow trend
        df["flow_trend"] = df["taker_buy_ratio"].diff(24)
        
        # Extreme flow flags
        df["flow_extreme_buy"] = (df["taker_buy_ratio"] > 0.8).astype(int)
        df["flow_extreme_sell"] = (df["taker_buy_ratio"] < 0.2).astype(int)
        
        logger.info("Calculated flow momentum features")
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer all flow-based features."""
        df = df.copy()
        
        df = self.calculate_flow_ratios(df)
        df = self.calculate_flow_divergence(df)
        df = self.calculate_flow_momentum(df)
        
        logger.info("Engineered all flow features")
        return df