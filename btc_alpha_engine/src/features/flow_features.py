"""Taker flow features for BTC Alpha Engine."""

import numpy as np
import pandas as pd
from typing import List, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


def calculate_flow_features(
    df: pd.DataFrame,
    buy_vol_col: str = "buy_volume",
    sell_vol_col: str = "sell_volume",
    buy_ratio_col: str = "taker_buy_ratio",
    windows: Optional[List[int]] = None
) -> pd.DataFrame:
    """Calculate taker flow features.
    
    Args:
        df: DataFrame with taker flow data
        buy_vol_col: Column name for buy volume
        sell_vol_col: Column name for sell volume
        buy_ratio_col: Column name for taker buy ratio
        windows: List of window sizes
        
    Returns:
        DataFrame with added features
    """
    if windows is None:
        windows = [6, 12, 24, 48]
    
    features_df = df.copy()
    buy_vol = df[buy_vol_col].fillna(0)
    sell_vol = df[sell_vol_col].fillna(0)
    total_vol = buy_vol + sell_vol
    buy_ratio = df[buy_ratio_col].fillna(0.5)
    
    # Basic flow features
    features_df["taker_total_volume"] = total_vol
    features_df["taker_buy_volume"] = buy_vol
    features_df["taker_sell_volume"] = sell_vol
    features_df["taker_buy_ratio"] = buy_ratio
    features_df["taker_sell_ratio"] = 1 - buy_ratio
    
    # Flow imbalance
    features_df["taker_flow_imbalance"] = buy_vol - sell_vol
    features_df["taker_flow_imbalance_ratio"] = np.where(
        total_vol > 0,
        (buy_vol - sell_vol) / total_vol,
        0
    )
    
    # Cumulative flow
    for window in windows:
        features_df[f"taker_buy_cum_{window}h"] = buy_vol.rolling(window).sum()
        features_df[f"taker_sell_cum_{window}h"] = sell_vol.rolling(window).sum()
        features_df[f"taker_flow_imbalance_cum_{window}h"] = (
            features_df[f"taker_buy_cum_{window}h"] - features_df[f"taker_sell_cum_{window}h"]
        )
    
    # Flow momentum (change in buy ratio)
    for window in windows:
        features_df[f"taker_buy_ratio_change_{window}h"] = buy_ratio.diff(window)
        features_df[f"taker_buy_ratio_ma_{window}h"] = buy_ratio.rolling(window).mean()
    
    # Flow extremes
    features_df["taker_buy_extreme"] = (buy_ratio > 0.7).astype(int)
    features_df["taker_sell_extreme"] = (buy_ratio < 0.3).astype(int)
    features_df["taker_flow_extreme"] = features_df["taker_buy_extreme"] - features_df["taker_sell_extreme"]
    
    # Flow divergence (buy ratio vs price)
    if "close" in df.columns:
        price_change = df["close"].pct_change()
        for window in windows:
            price_change_rolling = price_change.rolling(window).sum()
            buy_ratio_change = buy_ratio.diff(window)
            features_df[f"taker_price_divergence_{window}h"] = buy_ratio_change - price_change_rolling
    
    # Flow volatility
    for window in windows:
        features_df[f"taker_flow_volatility_{window}h"] = buy_ratio.rolling(window).std()
    
    # Flow trend
    features_df["taker_flow_trend_24h"] = buy_ratio.rolling(24).apply(
        lambda x: np.polyfit(range(len(x)), x, 1)[0] if len(x) > 1 else 0
    )
    
    return features_df