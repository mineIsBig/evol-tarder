"""Open interest features for BTC Alpha Engine."""

import numpy as np
import pandas as pd
from typing import List, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


def calculate_oi_features(
    df: pd.DataFrame,
    oi_col: str = "open_interest",
    price_col: str = "close",
    windows: Optional[List[int]] = None
) -> pd.DataFrame:
    """Calculate open interest features.
    
    Args:
        df: DataFrame with OI and price data
        oi_col: Column name for open interest
        price_col: Column name for price
        windows: List of window sizes
        
    Returns:
        DataFrame with added features
    """
    if windows is None:
        windows = [6, 12, 24, 48, 72]
    
    features_df = df.copy()
    oi = df[oi_col]
    price = df[price_col]
    
    # OI level features
    features_df["oi_level"] = oi
    features_df["oi_log"] = np.log(oi)
    
    # OI changes
    for window in windows:
        features_df[f"oi_change_{window}h"] = oi.diff(window)
        features_df[f"oi_change_pct_{window}h"] = oi.pct_change(window)
    
    # OI acceleration (change of change)
    for window in windows:
        features_df[f"oi_acceleration_{window}h"] = oi.diff(window).diff(window)
    
    # OI z-scores
    for window in windows:
        features_df[f"oi_zscore_{window}h"] = (
            (oi - oi.rolling(window).mean()) / oi.rolling(window).std()
        )
    
    # OI divergence vs price
    price_change = price.pct_change()
    oi_change = oi.pct_change()
    
    for window in windows:
        price_change_rolling = price_change.rolling(window).sum()
        oi_change_rolling = oi_change.rolling(window).sum()
        features_df[f"oi_price_divergence_{window}h"] = oi_change_rolling - price_change_rolling
    
    # OI trend
    features_df["oi_trend_24h"] = oi.rolling(24).apply(lambda x: np.polyfit(range(len(x)), x, 1)[0])
    features_df["oi_trend_72h"] = oi.rolling(72).apply(lambda x: np.polyfit(range(len(x)), x, 1)[0])
    
    # OI velocity (rate of change)
    features_df["oi_velocity"] = oi.diff()
    features_df["oi_velocity_ma_24"] = features_df["oi_velocity"].rolling(24).mean()
    
    # OI concentration (high OI relative to recent history)
    features_df["oi_concentration_24h"] = oi / oi.rolling(24).max()
    features_df["oi_concentration_72h"] = oi / oi.rolling(72).max()
    
    return features_df