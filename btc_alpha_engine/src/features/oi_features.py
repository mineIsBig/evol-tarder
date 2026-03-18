#!/usr/bin/env python3
"""Open Interest feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.log_config import get_logger

logger = get_logger(__name__)


def calculate_oi_level(open_interest: pd.Series) -> pd.Series:
    """Calculate OI level (current value)."""
    return open_interest


def calculate_oi_change(open_interest: pd.Series, periods: List[int] = [1, 4, 8, 24]) -> pd.DataFrame:
    """Calculate OI changes over multiple periods."""
    changes = {}
    for period in periods:
        changes[f'oi_change_{period}h'] = open_interest.diff(period)
        changes[f'oi_change_pct_{period}h'] = open_interest.pct_change(period)
    
    return pd.DataFrame(changes)


def calculate_oi_acceleration(open_interest: pd.Series, window: int = 24) -> pd.Series:
    """Calculate OI acceleration (second derivative)."""
    first_diff = open_interest.diff()
    acceleration = first_diff.diff()
    
    return acceleration


def calculate_oi_divergence(open_interest: pd.Series, prices: pd.Series, 
                            windows: List[int] = [12, 24, 48]) -> pd.DataFrame:
    """Calculate OI-price divergence."""
    divergences = {}
    
    for window in windows:
        # Calculate correlation between OI and price changes
        oi_change = open_interest.pct_change()
        price_change = prices.pct_change()
        
        rolling_corr = oi_change.rolling(window).corr(price_change)
        divergences[f'oi_price_corr_{window}h'] = rolling_corr
        
        # Divergence flag: OI up, price down (or vice versa)
        oi_up = oi_change > 0
        price_up = price_change > 0
        divergences[f'oi_price_divergence_{window}h'] = (oi_up != price_up).astype(int)
    
    return pd.DataFrame(divergences)


def calculate_oi_velocity(open_interest: pd.Series, windows: List[int] = [6, 12, 24]) -> pd.DataFrame:
    """Calculate OI velocity (rate of change)."""
    velocities = {}
    
    for window in windows:
        velocities[f'oi_velocity_{window}h'] = open_interest.diff(window) / window
    
    return pd.DataFrame(velocities)


def calculate_oi_features(df: pd.DataFrame, price_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Calculate all OI features."""
    if df.empty or 'open_interest' not in df.columns:
        return pd.DataFrame()
    
    features = pd.DataFrame(index=df.index)
    oi = df['open_interest']
    
    # Level
    features['oi_level'] = calculate_oi_level(oi)
    
    # Changes
    changes = calculate_oi_change(oi)
    features = pd.concat([features, changes], axis=1)
    
    # Acceleration
    features['oi_acceleration'] = calculate_oi_acceleration(oi)
    
    # Velocity
    velocities = calculate_oi_velocity(oi)
    features = pd.concat([features, velocities], axis=1)
    
    # Divergence (if price data available)
    if price_df is not None and 'close' in price_df.columns:
        divergences = calculate_oi_divergence(oi, price_df['close'])
        features = pd.concat([features, divergences], axis=1)
    
    return features
