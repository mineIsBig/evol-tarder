"""Liquidation features for BTC Alpha Engine."""

import numpy as np
import pandas as pd
from typing import List, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


def calculate_liquidation_features(
    df: pd.DataFrame,
    long_liq_col: str = "long_liquidations",
    short_liq_col: str = "short_liquidations",
    windows: Optional[List[int]] = None
) -> pd.DataFrame:
    """Calculate liquidation features.
    
    Args:
        df: DataFrame with liquidation data
        long_liq_col: Column name for long liquidations
        short_liq_col: Column name for short liquidations
        windows: List of window sizes
        
    Returns:
        DataFrame with added features
    """
    if windows is None:
        windows = [6, 12, 24, 48]
    
    features_df = df.copy()
    long_liq = df[long_liq_col].fillna(0)
    short_liq = df[short_liq_col].fillna(0)
    total_liq = long_liq + short_liq
    
    # Basic liquidation features
    features_df["liquidation_total"] = total_liq
    features_df["liquidation_long"] = long_liq
    features_df["liquidation_short"] = short_liq
    
    # Liquidation imbalance
    features_df["liquidation_imbalance"] = long_liq - short_liq
    features_df["liquidation_imbalance_ratio"] = np.where(
        total_liq > 0,
        (long_liq - short_liq) / total_liq,
        0
    )
    
    # Liquidation shocks (extreme values)
    for window in windows:
        threshold = total_liq.rolling(window).quantile(0.95)
        features_df[f"liquidation_shock_{window}h"] = (total_liq > threshold).astype(int)
    
    # Liquidation cascade features (consecutive high liquidation periods)
    for window in windows:
        liq_ma = total_liq.rolling(window).mean()
        liq_std = total_liq.rolling(window).std()
        features_df[f"liquidation_cascade_{window}h"] = np.where(
            total_liq > liq_ma + 2 * liq_std,
            1,
            0
        )
    
    # Cumulative liquidations
    for window in windows:
        features_df[f"liquidation_cum_{window}h"] = total_liq.rolling(window).sum()
        features_df[f"liquidation_long_cum_{window}h"] = long_liq.rolling(window).sum()
        features_df[f"liquidation_short_cum_{window}h"] = short_liq.rolling(window).sum()
    
    # Liquidation intensity (liquidations relative to recent average)
    for window in windows:
        liq_ma = total_liq.rolling(window).mean()
        features_df[f"liquidation_intensity_{window}h"] = np.where(
            liq_ma > 0,
            total_liq / liq_ma,
            0
        )
    
    # Long/short liquidation ratio
    features_df["liquidation_ls_ratio"] = np.where(
        short_liq > 0,
        long_liq / short_liq,
        np.where(long_liq > 0, np.inf, 1)
    )
    
    # Liquidation spike detection
    liq_24h_mean = total_liq.rolling(24).mean()
    liq_24h_std = total_liq.rolling(24).std()
    features_df["liquidation_spike"] = np.where(
        total_liq > liq_24h_mean + 3 * liq_24h_std,
        1,
        0
    )
    
    return features_df