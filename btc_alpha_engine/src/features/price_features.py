"""Price-based features for BTC Alpha Engine."""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional

from src.common.logging import get_logger

logger = get_logger(__name__)


def calculate_returns(prices: pd.Series, horizons: List[int]) -> Dict[str, pd.Series]:
    """Calculate returns for multiple horizons.
    
    Args:
        prices: Price series
        horizons: List of horizons in hours
        
    Returns:
        Dictionary of return series by horizon
    """
    returns = {}
    for horizon in horizons:
        returns[f"return_{horizon}h"] = prices.pct_change(horizon).shift(-horizon)
    return returns


def calculate_realized_volatility(returns: pd.Series, windows: List[int]) -> Dict[str, pd.Series]:
    """Calculate realized volatility for multiple windows.
    
    Args:
        returns: Return series
        windows: List of window sizes
        
    Returns:
        Dictionary of volatility series by window
    """
    vol_features = {}
    for window in windows:
        vol_features[f"realized_vol_{window}h"] = returns.rolling(window=window).std() * np.sqrt(24)  # Annualized
    return vol_features


def calculate_price_features(
    df: pd.DataFrame,
    price_col: str = "close",
    horizons: Optional[List[int]] = None,
    vol_windows: Optional[List[int]] = None
) -> pd.DataFrame:
    """Calculate all price-based features.
    
    Args:
        df: DataFrame with price data
        price_col: Column name for price data
        horizons: List of return horizons
        vol_windows: List of volatility windows
        
    Returns:
        DataFrame with added features
    """
    if horizons is None:
        horizons = [1, 4, 8, 12, 24]
    
    if vol_windows is None:
        vol_windows = [24, 48, 72, 168]  # 1d, 2d, 3d, 1w
    
    features_df = df.copy()
    prices = df[price_col]
    returns = prices.pct_change()
    
    # Calculate returns
    return_features = calculate_returns(prices, horizons)
    for key, value in return_features.items():
        features_df[key] = value
    
    # Calculate volatility
    vol_features = calculate_realized_volatility(returns, vol_windows)
    for key, value in vol_features.items():
        features_df[key] = value
    
    # Price level features
    features_df["price_zscore_24h"] = (prices - prices.rolling(24).mean()) / prices.rolling(24).std()
    features_df["price_zscore_72h"] = (prices - prices.rolling(72).mean()) / prices.rolling(72).std()
    features_df["price_zscore_168h"] = (prices - prices.rolling(168).mean()) / prices.rolling(168).std()
    
    # Moving averages
    features_df["sma_24"] = prices.rolling(24).mean()
    features_df["sma_72"] = prices.rolling(72).mean()
    features_df["sma_168"] = prices.rolling(168).mean()
    
    # Price ratios to moving averages
    features_df["price_sma_24_ratio"] = prices / features_df["sma_24"]
    features_df["price_sma_72_ratio"] = prices / features_df["sma_72"]
    features_df["price_sma_168_ratio"] = prices / features_df["sma_168"]
    
    # Price momentum
    features_df["momentum_24h"] = prices / prices.shift(24) - 1
    features_df["momentum_72h"] = prices / prices.shift(72) - 1
    features_df["momentum_168h"] = prices / prices.shift(168) - 1
    
    return features_df