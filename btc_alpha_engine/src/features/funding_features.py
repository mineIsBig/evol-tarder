"""Funding rate features for BTC Alpha Engine."""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


def calculate_funding_features(
    df: pd.DataFrame,
    funding_col: str = "funding_rate",
    windows: Optional[List[int]] = None
) -> pd.DataFrame:
    """Calculate funding rate features.
    
    Args:
        df: DataFrame with funding data
        funding_col: Column name for funding rate
        windows: List of window sizes for calculations
        
    Returns:
        DataFrame with added features
    """
    if windows is None:
        windows = [6, 12, 24, 48, 72]
    
    features_df = df.copy()
    funding = df[funding_col]
    
    # Funding level features
    features_df["funding_level"] = funding
    features_df["funding_abs"] = funding.abs()
    
    # Funding changes
    for window in windows:
        features_df[f"funding_change_{window}h"] = funding.diff(window)
        features_df[f"funding_change_pct_{window}h"] = funding.pct_change(window)
    
    # Funding z-scores
    for window in windows:
        features_df[f"funding_zscore_{window}h"] = (
            (funding - funding.rolling(window).mean()) / funding.rolling(window).std()
        )
    
    # Funding persistence (consecutive same sign)
    funding_sign = np.sign(funding)
    features_df["funding_persistence"] = (
        funding_sign.groupby((funding_sign != funding_sign.shift()).cumsum()).cumcount()
    )
    
    # Extreme funding flags
    features_df["funding_extreme_high"] = (funding > funding.quantile(0.95)).astype(int)
    features_df["funding_extreme_low"] = (funding < funding.quantile(0.05)).astype(int)
    features_df["funding_extreme"] = features_df["funding_extreme_high"] - features_df["funding_extreme_low"]
    
    # Funding trend
    features_df["funding_trend_24h"] = funding.rolling(24).apply(lambda x: np.polyfit(range(len(x)), x, 1)[0])
    features_df["funding_trend_72h"] = funding.rolling(72).apply(lambda x: np.polyfit(range(len(x)), x, 1)[0])
    
    # Funding volatility
    for window in windows:
        features_df[f"funding_volatility_{window}h"] = funding.rolling(window).std()
    
    return features_df