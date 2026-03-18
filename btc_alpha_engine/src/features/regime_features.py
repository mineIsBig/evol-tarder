#!/usr/bin/env python3
"""Regime detection feature engineering for BTC Alpha Engine."""
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np

from src.common.log_config import get_logger

logger = get_logger(__name__)


def detect_trend_regime(prices: pd.Series, short_window: int = 24, long_window: int = 96) -> pd.Series:
    """Detect trend regime using moving average crossovers."""
    ma_short = prices.rolling(short_window).mean()
    ma_long = prices.rolling(long_window).mean()
    
    regime = pd.Series(index=prices.index, data=0)
    regime[ma_short > ma_long] = 1  # Trend up
    regime[ma_short < ma_long] = -1  # Trend down
    
    return regime


def detect_mean_reversion_regime(prices: pd.Series, zscore_threshold: float = 2.0) -> pd.Series:
    """Detect mean reversion regime using z-scores."""
    ma = prices.rolling(48).mean()
    std = prices.rolling(48).std()
    zscore = (prices - ma) / (std + 1e-10)
    
    regime = pd.Series(index=prices.index, data=0)
    regime[zscore > zscore_threshold] = -1  # Overbought (expect reversion down)
    regime[zscore < -zscore_threshold] = 1  # Oversold (expect reversion up)
    
    return regime


def detect_crowded_long_regime(funding_rates: pd.Series, long_short_ratio: pd.Series,
                                funding_threshold: float = 0.0005, 
                                ls_threshold: float = 1.5) -> pd.Series:
    """Detect crowded long regime."""
    regime = pd.Series(index=funding_rates.index, data=0)
    
    # High funding + high long/short ratio = crowded long
    crowded = (funding_rates > funding_threshold) & (long_short_ratio > ls_threshold)
    regime[crowded] = 1
    
    return regime


def detect_crowded_short_regime(funding_rates: pd.Series, long_short_ratio: pd.Series,
                                 funding_threshold: float = -0.0005, 
                                 ls_threshold: float = 0.67) -> pd.Series:
    """Detect crowded short regime."""
    regime = pd.Series(index=funding_rates.index, data=0)
    
    # Negative funding + low long/short ratio = crowded short
    crowded = (funding_rates < funding_threshold) & (long_short_ratio < ls_threshold)
    regime[crowded] = 1
    
    return regime


def detect_panic_flush_regime(liquidations: pd.Series, prices: pd.Series,
                               liq_threshold_multiplier: float = 3.0) -> pd.Series:
    """Detect panic flush regime (high liquidations + sharp price move)."""
    # Calculate liquidation z-score
    liq_ma = liquidations.rolling(168).mean()  # 1 week
    liq_std = liquidations.rolling(168).std()
    liq_zscore = (liquidations - liq_ma) / (liq_std + 1e-10)
    
    # Calculate price change
    price_change = prices.pct_change()
    
    regime = pd.Series(index=liquidations.index, data=0)
    
    # High liquidations + sharp price drop = panic flush
    panic = (liq_zscore > liq_threshold_multiplier) & (price_change < -0.02)
    regime[panic] = 1
    
    return regime


def detect_squeeze_regime(funding_rates: pd.Series, open_interest: pd.Series,
                           prices: pd.Series) -> pd.Series:
    """Detect squeeze regime (funding divergence from OI/price)."""
    # Calculate OI change
    oi_change = open_interest.pct_change()
    
    # Calculate price change
    price_change = prices.pct_change()
    
    regime = pd.Series(index=funding_rates.index, data=0)
    
    # Squeeze: OI up, price up, but funding not increasing (shorts trapped)
    squeeze_long = (oi_change > 0) & (price_change > 0.01) & (funding_rates < 0.0001)
    regime[squeeze_long] = 1
    
    # Squeeze: OI up, price down, but funding not decreasing (longs trapped)
    squeeze_short = (oi_change > 0) & (price_change < -0.01) & (funding_rates > -0.0001)
    regime[squeeze_short] = -1
    
    return regime


def calculate_regime_features(price_df: pd.DataFrame, funding_df: Optional[pd.DataFrame] = None,
                               oi_df: Optional[pd.DataFrame] = None, 
                               liquidation_df: Optional[pd.DataFrame] = None,
                               long_short_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Calculate all regime features."""
    if price_df.empty:
        return pd.DataFrame()
    
    features = pd.DataFrame(index=price_df.index)
    prices = price_df['close']
    
    # Trend regime
    features['regime_trend'] = detect_trend_regime(prices)
    
    # Mean reversion regime
    features['regime_mean_revert'] = detect_mean_reversion_regime(prices)
    
    # Crowded regimes (if funding and long/short data available)
    if funding_df is not None and long_short_df is not None:
        features['regime_crowded_long'] = detect_crowded_long_regime(
            funding_df['funding_rate'], long_short_df['long_short_ratio']
        )
        features['regime_crowded_short'] = detect_crowded_short_regime(
            funding_df['funding_rate'], long_short_df['long_short_ratio']
        )
    
    # Panic flush (if liquidation data available)
    if liquidation_df is not None:
        features['regime_panic_flush'] = detect_panic_flush_regime(
            liquidation_df['total_liquidations_usd'], prices
        )
    
    # Squeeze (if funding and OI data available)
    if funding_df is not None and oi_df is not None:
        features['regime_squeeze'] = detect_squeeze_regime(
            funding_df['funding_rate'], oi_df['open_interest'], prices
        )
    
    return features
