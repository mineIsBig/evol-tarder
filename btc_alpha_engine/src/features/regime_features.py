"""Regime detection features for BTC Alpha Engine."""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional

from src.common.logging import get_logger
from src.common.types import Regime

logger = get_logger(__name__)


def detect_trend_regime(
    prices: pd.Series,
    short_window: int = 24,
    long_window: int = 72
) -> pd.Series:
    """Detect trend regime based on moving averages.
    
    Args:
        prices: Price series
        short_window: Short-term MA window
        long_window: Long-term MA window
        
    Returns:
        Series with regime labels
    """
    short_ma = prices.rolling(short_window).mean()
    long_ma = prices.rolling(long_window).mean()
    
    regime = pd.Series(index=prices.index, dtype=object)
    regime[short_ma > long_ma] = Regime.TREND_UP.value
    regime[short_ma <= long_ma] = Regime.TREND_DOWN.value
    regime[short_ma.isna() | long_ma.isna()] = Regime.UNKNOWN.value
    
    return regime


def detect_mean_reversion_regime(
    prices: pd.Series,
    window: int = 24,
    threshold: float = 2.0
) -> pd.Series:
    """Detect mean reversion regime based on z-scores.
    
    Args:
        prices: Price series
        window: Lookback window
        threshold: Z-score threshold
        
    Returns:
        Series with regime flags
    """
    zscore = (prices - prices.rolling(window).mean()) / prices.rolling(window).std()
    
    regime = pd.Series(index=prices.index, dtype=object)
    regime[zscore.abs() > threshold] = Regime.MEAN_REVERT.value
    regime[zscore.abs() <= threshold] = Regime.UNKNOWN.value
    
    return regime


def detect_crowding_regime(
    long_short_ratio: pd.Series,
    threshold_high: float = 2.0,
    threshold_low: float = 0.5
) -> pd.Series:
    """Detect crowding regime based on long/short ratios.
    
    Args:
        long_short_ratio: Long/short ratio series
        threshold_high: High ratio threshold (crowded long)
        threshold_low: Low ratio threshold (crowded short)
        
    Returns:
        Series with regime labels
    """
    regime = pd.Series(index=long_short_ratio.index, dtype=object)
    regime[long_short_ratio > threshold_high] = Regime.CROWDED_LONG.value
    regime[long_short_ratio < threshold_low] = Regime.CROWDED_SHORT.value
    regime[(long_short_ratio >= threshold_low) & (long_short_ratio <= threshold_high)] = Regime.UNKNOWN.value
    
    return regime


def detect_panic_flush(
    liquidations: pd.Series,
    returns: pd.Series,
    liq_threshold: float = 3.0,
    return_threshold: float = -0.05
) -> pd.Series:
    """Detect panic flush regime (high liquidations + large negative returns).
    
    Args:
        liquidations: Liquidation volume series
        returns: Return series
        liq_threshold: Liquidation z-score threshold
        return_threshold: Return threshold
        
    Returns:
        Series with regime flags
    """
    liq_zscore = (liquidations - liquidations.rolling(24).mean()) / liquidations.rolling(24).std()
    
    regime = pd.Series(index=liquidations.index, dtype=object)
    regime[(liq_zscore > liq_threshold) & (returns < return_threshold)] = Regime.PANIC_FLUSH.value
    regime[~((liq_zscore > liq_threshold) & (returns < return_threshold))] = Regime.UNKNOWN.value
    
    return regime


def detect_squeeze(
    funding_rate: pd.Series,
    oi_change: pd.Series,
    returns: pd.Series,
    funding_threshold: float = 0.001,
    oi_threshold: float = 0.05,
    return_threshold: float = 0.03
) -> pd.Series:
    """Detect squeeze regime (extreme funding + OI change + price move).
    
    Args:
        funding_rate: Funding rate series
        oi_change: Open interest change series
        returns: Return series
        funding_threshold: Funding rate threshold
        oi_threshold: OI change threshold
        return_threshold: Return threshold
        
    Returns:
        Series with regime flags
    """
    regime = pd.Series(index=funding_rate.index, dtype=object)
    
    # Long squeeze (high positive funding + OI drop + price drop)
    long_squeeze = (
        (funding_rate > funding_threshold) &
        (oi_change < -oi_threshold) &
        (returns < -return_threshold)
    )
    
    # Short squeeze (high negative funding + OI drop + price rise)
    short_squeeze = (
        (funding_rate < -funding_threshold) &
        (oi_change < -oi_threshold) &
        (returns > return_threshold)
    )
    
    regime[long_squeeze | short_squeeze] = Regime.SQUEEZE.value
    regime[~(long_squeeze | short_squeeze)] = Regime.UNKNOWN.value
    
    return regime


def calculate_regime_features(
    df: pd.DataFrame,
    price_col: str = "close",
    funding_col: str = "funding_rate",
    oi_col: str = "open_interest",
    liq_col: str = "liquidation_total",
    ls_ratio_col: str = "long_short_ratio"
) -> pd.DataFrame:
    """Calculate all regime features.
    
    Args:
        df: DataFrame with market data
        price_col: Column name for price
        funding_col: Column name for funding rate
        oi_col: Column name for open interest
        liq_col: Column name for liquidations
        ls_ratio_col: Column name for long/short ratio
        
    Returns:
        DataFrame with added regime features
    """
    features_df = df.copy()
    prices = df[price_col]
    returns = prices.pct_change()
    
    # Trend regime
    features_df["regime_trend"] = detect_trend_regime(prices)
    
    # Mean reversion regime
    features_df["regime_mean_revert"] = detect_mean_reversion_regime(prices)
    
    # Crowding regime
    if ls_ratio_col in df.columns:
        features_df["regime_crowding"] = detect_crowding_regime(df[ls_ratio_col])
    
    # Panic flush
    if liq_col in df.columns:
        features_df["regime_panic"] = detect_panic_flush(df[liq_col], returns)
    
    # Squeeze
    if funding_col in df.columns and oi_col in df.columns:
        oi_change = df[oi_col].pct_change()
        features_df["regime_squeeze"] = detect_squeeze(df[funding_col], oi_change, returns)
    
    # Combined regime indicator
    features_df["regime_primary"] = features_df["regime_trend"].fillna(Regime.UNKNOWN.value)
    
    # Regime confidence (based on strength of signal)
    features_df["regime_confidence"] = 0.5  # Default confidence
    
    # One-hot encode regimes for modeling
    for regime in [Regime.TREND_UP, Regime.TREND_DOWN, Regime.MEAN_REVERT, 
                   Regime.CROWDED_LONG, Regime.CROWDED_SHORT, Regime.PANIC_FLUSH, Regime.SQUEEZE]:
        col_name = f"is_{regime.value}"
        features_df[col_name] = (features_df["regime_primary"] == regime.value).astype(int)
    
    return features_df