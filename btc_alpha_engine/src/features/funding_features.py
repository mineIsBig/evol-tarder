#!/usr/bin/env python3
"""Funding rate feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src.common.log_config import get_logger

logger = get_logger(__name__)


def calculate_funding_level(funding_rates: pd.Series) -> pd.Series:
    """Calculate funding rate level (current value)."""
    return funding_rates


def calculate_funding_change(funding_rates: pd.Series, periods: List[int] = [1, 4, 8, 24]) -> pd.DataFrame:
    """Calculate funding rate changes over multiple periods."""
    changes = {}
    for period in periods:
        changes[f'funding_change_{period}h'] = funding_rates.diff(period)
    
    return pd.DataFrame(changes)


def calculate_funding_zscore(funding_rates: pd.Series, windows: List[int] = [24, 48, 96]) -> pd.DataFrame:
    """Calculate funding rate z-scores."""
    zscores = {}
    for window in windows:
        ma = funding_rates.rolling(window).mean()
        std = funding_rates.rolling(window).std()
        zscores[f'funding_zscore_{window}h'] = (funding_rates - ma) / std
    
    return pd.DataFrame(zscores)


def calculate_funding_persistence(funding_rates: pd.Series, windows: List[int] = [6, 12, 24]) -> pd.DataFrame:
    """Calculate funding rate persistence (consecutive same-direction periods)."""
    persistence = {}
    
    for window in windows:
        # Count consecutive positive/negative funding rates
        sign = np.sign(funding_rates)
        pos_streak = (sign > 0).astype(int).groupby((sign <= 0).cumsum()).cumsum()
        neg_streak = (sign < 0).astype(int).groupby((sign >= 0).cumsum()).cumsum()
        
        persistence[f'funding_pos_persist_{window}h'] = pos_streak
        persistence[f'funding_neg_persist_{window}h'] = neg_streak
    
    return pd.DataFrame(persistence)


def calculate_funding_extreme_flags(funding_rates: pd.Series, 
                                   percentiles: List[float] = [0.05, 0.95]) -> pd.DataFrame:
    """Calculate extreme funding rate flags."""
    flags = {}
    
    # Calculate rolling percentiles
    for p in percentiles:
        pct_name = f"{int(p*100)}pct"
        rolling_pct = funding_rates.rolling(168).quantile(p)  # 1 week lookback
        
        if p < 0.5:
            flags[f'funding_extreme_low_{pct_name}'] = (funding_rates <= rolling_pct).astype(int)
        else:
            flags[f'funding_extreme_high_{pct_name}'] = (funding_rates >= rolling_pct).astype(int)
    
    return pd.DataFrame(flags)


def calculate_funding_ema(funding_rates: pd.Series, spans: List[int] = [6, 12, 24]) -> pd.DataFrame:
    """Calculate exponential moving averages of funding rates."""
    emas = {}
    for span in spans:
        emas[f'funding_ema_{span}h'] = funding_rates.ewm(span=span).mean()
    
    return pd.DataFrame(emas)


def calculate_funding_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate all funding rate features."""
    if df.empty or 'funding_rate' not in df.columns:
        return pd.DataFrame()
    
    features = pd.DataFrame(index=df.index)
    funding_rates = df['funding_rate']
    
    # Level
    features['funding_level'] = calculate_funding_level(funding_rates)
    
    # Changes
    changes = calculate_funding_change(funding_rates)
    features = pd.concat([features, changes], axis=1)
    
    # Z-scores
    zscores = calculate_funding_zscore(funding_rates)
    features = pd.concat([features, zscores], axis=1)
    
    # Persistence
    persistence = calculate_funding_persistence(funding_rates)
    features = pd.concat([features, persistence], axis=1)
    
    # Extreme flags
    extreme_flags = calculate_funding_extreme_flags(funding_rates)
    features = pd.concat([features, extreme_flags], axis=1)
    
    # EMAs
    emas = calculate_funding_ema(funding_rates)
    features = pd.concat([features, emas], axis=1)
    
    return features
