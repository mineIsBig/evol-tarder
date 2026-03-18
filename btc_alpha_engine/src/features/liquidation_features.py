#!/usr/bin/env python3
"""Liquidation feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.log_config import get_logger

logger = get_logger(__name__)


def calculate_liquidation_imbalance(df: pd.DataFrame) -> pd.Series:
    """Calculate liquidation imbalance (long vs short)."""
    long_liq = df['long_liquidations_usd']
    short_liq = df['short_liquidations_usd']
    
    total = long_liq + short_liq
    imbalance = (long_liq - short_liq) / (total + 1e-10)  # Avoid division by zero
    
    return imbalance


def calculate_liquidation_shock(df: pd.DataFrame, windows: List[int] = [1, 4, 8]) -> pd.DataFrame:
    """Calculate liquidation shock features (sudden spikes)."""
    shocks = {}
    total_liq = df['total_liquidations_usd']
    
    for window in windows:
        # Z-score of liquidations
        ma = total_liq.rolling(window * 24).mean()  # Use longer window for baseline
        std = total_liq.rolling(window * 24).std()
        shocks[f'liq_shock_zscore_{window}h'] = (total_liq - ma) / (std + 1e-10)
        
        # Shock flag (above 2 std)
        shocks[f'liq_shock_flag_{window}h'] = (shocks[f'liq_shock_zscore_{window}h'] > 2).astype(int)
    
    return pd.DataFrame(shocks)


def calculate_liquidation_cascade(df: pd.DataFrame, window: int = 6) -> pd.Series:
    """Detect liquidation cascade (consecutive high liquidation periods)."""
    total_liq = df['total_liquidations_usd']
    
    # Calculate rolling mean
    rolling_mean = total_liq.rolling(window * 24).mean()
    
    # Flag periods with liquidations above 2x mean
    high_liq = (total_liq > 2 * rolling_mean).astype(int)
    
    # Count consecutive high liquidation periods
    cascade = high_liq.groupby((high_liq == 0).cumsum()).cumsum()
    
    return cascade


def calculate_liquidation_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate all liquidation features."""
    if df.empty:
        return pd.DataFrame()
    
    features = pd.DataFrame(index=df.index)
    
    # Total liquidations
    features['liq_total'] = df['total_liquidations_usd']
    features['liq_long'] = df['long_liquidations_usd']
    features['liq_short'] = df['short_liquidations_usd']
    
    # Imbalance
    features['liq_imbalance'] = calculate_liquidation_imbalance(df)
    
    # Shock features
    shocks = calculate_liquidation_shock(df)
    features = pd.concat([features, shocks], axis=1)
    
    # Cascade
    features['liq_cascade'] = calculate_liquidation_cascade(df)
    
    # Ratios
    features['liq_long_ratio'] = df['long_liquidations_usd'] / (df['total_liquidations_usd'] + 1e-10)
    features['liq_short_ratio'] = df['short_liquidations_usd'] / (df['total_liquidations_usd'] + 1e-10)
    
    return features
