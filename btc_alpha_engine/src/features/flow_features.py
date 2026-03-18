#!/usr/bin/env python3
"""Taker flow feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.log_config import get_logger

logger = get_logger(__name__)


def calculate_taker_ratio(df: pd.DataFrame) -> pd.Series:
    """Calculate taker buy/sell ratio."""
    buy_vol = df['buy_volume']
    sell_vol = df['sell_volume']
    
    ratio = buy_vol / (sell_vol + 1e-10)
    return ratio


def calculate_taker_imbalance(df: pd.DataFrame) -> pd.Series:
    """Calculate taker volume imbalance."""
    buy_vol = df['buy_volume']
    sell_vol = df['sell_volume']
    
    total = buy_vol + sell_vol
    imbalance = (buy_vol - sell_vol) / (total + 1e-10)
    
    return imbalance


def calculate_taker_momentum(df: pd.DataFrame, windows: List[int] = [4, 8, 24]) -> pd.DataFrame:
    """Calculate taker flow momentum."""
    momentum = {}
    
    for window in windows:
        buy_ma = df['buy_volume'].rolling(window).mean()
        sell_ma = df['sell_volume'].rolling(window).mean()
        
        momentum[f'taker_buy_momentum_{window}h'] = df['buy_volume'] / (buy_ma + 1e-10)
        momentum[f'taker_sell_momentum_{window}h'] = df['sell_volume'] / (sell_ma + 1e-10)
    
    return pd.DataFrame(momentum)


def calculate_taker_divergence(df: pd.DataFrame, prices: pd.Series, 
                               windows: List[int] = [12, 24]) -> pd.DataFrame:
    """Calculate taker flow-price divergence."""
    divergences = {}
    
    for window in windows:
        # Taker imbalance
        imbalance = calculate_taker_imbalance(df)
        
        # Price change
        price_change = prices.pct_change()
        
        # Correlation
        rolling_corr = imbalance.rolling(window).corr(price_change)
        divergences[f'taker_price_corr_{window}h'] = rolling_corr
        
        # Divergence flag
        taker_bullish = imbalance > 0
        price_bullish = price_change > 0
        divergences[f'taker_price_divergence_{window}h'] = (taker_bullish != price_bullish).astype(int)
    
    return pd.DataFrame(divergences)


def calculate_taker_features(df: pd.DataFrame, price_series: Optional[pd.Series] = None) -> pd.DataFrame:
    """Calculate all taker flow features."""
    if df.empty:
        return pd.DataFrame()
    
    features = pd.DataFrame(index=df.index)
    
    # Basic ratios
    features['taker_ratio'] = calculate_taker_ratio(df)
    features['taker_imbalance'] = calculate_taker_imbalance(df)
    
    # Volumes
    features['taker_buy_vol'] = df['buy_volume']
    features['taker_sell_vol'] = df['sell_volume']
    features['taker_total_vol'] = df['buy_volume'] + df['sell_volume']
    
    # Momentum
    momentum = calculate_taker_momentum(df)
    features = pd.concat([features, momentum], axis=1)
    
    # Divergence (if price data available)
    if price_series is not None:
        divergences = calculate_taker_divergence(df, price_series)
        features = pd.concat([features, divergences], axis=1)
    
    return features
